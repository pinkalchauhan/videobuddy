from langchain_huggingface import HuggingFaceEmbeddings,HuggingFaceEndpoint,ChatHuggingFace
import os
from dotenv import load_dotenv

load_dotenv()

llm_model_id = "meta-llama/Meta-Llama-3-8B-Instruct"
llm_embeddings_model_id = "sentence-transformers/all-MiniLM-L6-v2"
embedding_model = HuggingFaceEmbeddings(model=llm_embeddings_model_id)

# Initialize the HuggingFace LLM endpoint
llm = HuggingFaceEndpoint(
    repo_id=llm_model_id,
    task="text-generation",
    huggingfacehub_api_token=os.getenv("HUGGINGFACEHUB_ACCESS_TOKEN")
)

model = ChatHuggingFace(llm=llm, temperature=0.2)