import sys
import os
from datetime import datetime
from uuid import uuid4
from dotenv import load_dotenv

# Import local modules
from .models import db, Video, ChatMessage

# Import external libraries
from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled,NoTranscriptFound
from langchain_core.runnables import RunnableParallel, RunnablePassthrough, RunnableLambda
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_experimental.text_splitter import SemanticChunker
from langchain_community.vectorstores import FAISS
from langchain_core.prompts import PromptTemplate
from pinecone import Pinecone, ServerlessSpec
from langchain_pinecone import PineconeVectorStore

# Import from llm_model directory (correct path)
from .llm_model.prompt import prompt, prompt_with_history
from .llm_model.output_parser import parser
from .llm_model.models import model, embedding_model

#Import from utils
from .utils import translate_text

load_dotenv(override=True)

class VideoService:
    @staticmethod
    def create_or_get_video(video_id, title=None, platform='youtube'):
        """Create a new video record or get existing one"""
        video = Video.query.filter_by(video_id=video_id).first()
        
        if not video:
            video = Video(
                video_id=video_id,
                title=title or f"Video {video_id}",
                platform=platform
            )
            db.session.add(video)
            db.session.commit()
        
        return video
    
    @staticmethod
    def get_video_by_id(video_id):
        """Get video by video_id"""
        return Video.query.filter_by(video_id=video_id).first()
    
    @staticmethod
    def get_all_videos():
        """Get all videos"""
        return Video.query.all()

class LLMModelService:
    pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
    
    @staticmethod
    def get_video_chunks(transcript):
        splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
        chunks  = splitter.create_documents([transcript])
        # semantic_chunker = SemanticChunker(embedding_model, breakpoint_threshold_type="percentile",breakpoint_threshold_amount=0.8)
        # semantic_chunks = semantic_chunker.create_documents([transcript])
        return chunks
    @staticmethod
    def get_video_transcript(video_id):
        try:
            transcript_list = YouTubeTranscriptApi.get_transcript(video_id, languages=["en"])
            transcript = " ".join(chunk["text"] for chunk in transcript_list)
            return transcript
        except TranscriptsDisabled:
            return False
        except NoTranscriptFound:
            transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
            lang = [lang for lang in transcript_list]
            if not lang:
                return False
            lang = lang[0].language_code
            transcript = YouTubeTranscriptApi.get_transcript(video_id,languages=[lang])
            transcript = " ".join(chunk["text"] for chunk in transcript)
            transcript = translate_text(transcript,source_lang=lang)
            print(transcript)
            return transcript
        
    @staticmethod
    def video_retriever(video_id):
        try:
            index_name = f"yt-{video_id.lower()}-index"       
            if index_name not in LLMModelService.pc.list_indexes().names():
                transcript = LLMModelService.get_video_transcript(video_id)
                chunks = LLMModelService.get_video_chunks(transcript=transcript)
                texts = [chunk.page_content for chunk in chunks]
                embeddings = embedding_model.embed_documents(texts)
                if embeddings:
                    LLMModelService.pc.create_index(
                        index_name,
                        dimension=len(embeddings[0]),
                        metric="cosine",
                        spec=ServerlessSpec(
                            cloud="aws",
                            region=os.getenv("PINECONE_REGION", "us-east-1")
                        )
                    )
                    index = LLMModelService.pc.Index(index_name)
                    vectors = [
                        {
                            "id": str(uuid4()),
                            "values": vector,
                            "metadata": {"text": text}
                        }
                        for vector, text in zip(embeddings, texts)
                    ]

                    index.upsert(vectors=vectors)
                    print(f"✅ Indexed {len(vectors)} chunks into Pinecone.")
            else:
                print(f"Index {index_name} already exists. Skipping indexing.")
    
            vector_store = PineconeVectorStore(
                    index_name=index_name,
                    embedding=embedding_model,
                    pinecone_api_key=os.getenv("PINECONE_API_KEY")
                )
            retriever = vector_store.as_retriever(
                search_type="similarity",
                search_kwargs={"k": 4}
            )
            return retriever

        except Exception as e:
            print(f"Error during text indexing: {e}")
            return None

    @staticmethod
    def format_docs(retrieved_docs):
        context_text = "\n\n".join(doc.page_content for doc in retrieved_docs)
        print("="*100)
        print(context_text)
        print("="*100)
        return context_text
    
    @staticmethod
    def format_for_prompt(video_id, limit=None):
        """Format chat history for AI prompt"""
        try:
            if limit:
                chat_history = ChatService.get_chat_history_for_model(video_id, limit)
            else:
                chat_history = ChatService.get_chat_history_for_model(video_id)

            if not chat_history:
                return False
            
            formatted = []
            for msg in chat_history:
                formatted.append(("human", {msg.question}))
                formatted.append(("system", {msg.response}))
            
            return formatted
            
        except Exception as e:
            print(f"❌ Error formatting chat history: {e}")
            return "Error retrieving conversation history."
            
    @staticmethod
    def get_model_response(video_id, question):
        try:
            retriever = LLMModelService.video_retriever(video_id= video_id)
            chat_prompt = LLMModelService.format_for_prompt(video_id)
            if chat_prompt:
                # Get chat history
            
                selected_prompt = prompt_with_history
                
                # Create chain with history
                parallel_chain = RunnableParallel({
                    'context': retriever | RunnableLambda(LLMModelService.format_docs),
                    'question': RunnablePassthrough(),
                    'chat_history': RunnableLambda(lambda x: chat_prompt)
                })
            else:
                # Use basic prompt without history
                selected_prompt = prompt
                
                # Create chain without history
                parallel_chain = RunnableParallel({
                    'context': retriever | RunnableLambda(LLMModelService.format_docs),
                    'question': RunnablePassthrough()
                })
            main_chain = parallel_chain | selected_prompt | model | parser
            return main_chain.invoke(question)
            
        except Exception as e:
            print(f"Error initializing vector store: {e}")
            return None

class ChatService:
    @staticmethod
    def save_chat_message(video_id, question, response, video_timestamp=0.0):
        """Save a chat message to database"""
        # Ensure video exists
        VideoService.create_or_get_video(video_id)
        
        chat_message = ChatMessage(
            video_id=video_id,
            question=question,
            response=response,
            video_timestamp=video_timestamp
        )
        
        db.session.add(chat_message)
        db.session.commit()
        
        return chat_message
    
    @staticmethod
    def get_chat_history(video_id, limit=50):
        """Get chat history for a specific video"""
        return ChatMessage.query.filter_by(video_id=video_id)\
                               .order_by(ChatMessage.created_at.desc())\
                               .limit(limit).all()
    @staticmethod
    def get_chat_history_for_model(video_id, limit=None):
        """Get chat history for a specific video"""
        if limit:
            return ChatMessage.query.filter_by(video_id=video_id)\
                                   .order_by(ChatMessage.created_at.asc())\
                                   .limit(limit).all()
        return ChatMessage.query.filter_by(video_id=video_id)\
                               .order_by(ChatMessage.created_at.asc()).all()

    @staticmethod
    def get_all_chat_history():
        """Get all chat messages"""
        return ChatMessage.query.order_by(ChatMessage.created_at.desc()).all()

    @staticmethod
    def get_format_chat_history_for_prompt(video_id, limit=None):
        """Format chat history for AI prompt"""
        try:
            if limit:
                chat_history = ChatMessage.query.filter_by(video_id=video_id)\
                               .order_by(ChatMessage.created_at.asc())\
                               .limit(limit).all()
            else:
                chat_history = ChatMessage.query.filter_by(video_id=video_id)\
                               .order_by(ChatMessage.created_at.asc()).all()

            if not chat_history:
                return "No previous conversation history."
            
            formatted = []
            for msg in chat_history:
                formatted.append(("human", {msg.question}))
                formatted.append(("system", {msg.response}))
            
            return formatted
            
        except Exception as e:
            print(f"❌ Error formatting chat history: {e}")
            return "Error retrieving conversation history."
    
    @staticmethod
    def clear_chat_history(video_id):
        """Clear chat history for a specific video"""
        deleted_count = ChatMessage.query.filter_by(video_id=video_id).delete()
        db.session.commit()
        return deleted_count
