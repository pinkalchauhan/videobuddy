from langchain_core.prompts import PromptTemplate
from langchain_core.prompts import ChatPromptTemplate


previous_context = []

prompt  = ChatPromptTemplate([
    ('system','Your name is Jarvis.'),
    ('system','You are a helpful AI expert. \
     Answer it from the provided transcript context \
     if context is not provided then Answer accordingly '
     'but if context is provided then must answer it from context.' ),
     ('system', '''You are a helpful AI expert analyzing video content.
     Answer questions based on the provided transcript context and previous conversation.
     Context from video transcript: {context}
    '''),
    ('human', '{question}')
    
])
prompt_with_history = ChatPromptTemplate.from_messages([
    ('system', 'Your name is Jarvis.'),
    ('system', '''You are a helpful AI expert analyzing video content.
     Answer questions based on the provided transcript context and previous conversation.
     
     Context from video transcript: {context}
     
     Previous conversation:
     {chat_history}'''),
    ('human', '{question}')
])
# prompt = PromptTemplate(
#     template="""
#       You are a helpful assistant.
#       Answer ONLY from the provided transcript context.
#       If the context is insufficient, just say you don't know.

#       {context}
#       Question: {question}
#     """,
#     input_variables = ['context', 'question']
# )