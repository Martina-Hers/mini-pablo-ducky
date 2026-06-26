import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI

#Load environment variables 
load_dotenv()

#intialize OpenAI client
def get_api_key():
    """Get OpenAI API key from .env file, then fall back to streamlit secrets
    """
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        try:
            api_key = st.secrets.get("OPENAI_API_KEY")
        except Exception:
            pass
    return api_key
api_key = get_api_key()
client = OpenAI(api_key=api_key) if api_key else None

#define the model 
MODEL = "gpt-5.2"

#set the page configuration 
st.set_page_config(
    page_title="🦆 Mini Pablo Ducky",
    page_icon = "🦆",
    layout="wide",
    initial_sidebar_state="expanded",
)

#Main app content
st.title("🦆 Mini Pablo Ducky")

#Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "vector_store_id" not in st.session_state:
    st.session_state.vector_store_id = None
#to continue with the conversation 
if "previous_response_id" not in st.session_state:
    st.session_state.previous_response_id = None 

#Function to load the vector store 
def load_vector_store():
    """
    Return the vector store ID from Streamlit secrets or environment variables.

    Looks for VECTOR_STORE_ID first in Streamlit secrets, then in the environment.
    If no vector store ID is found, displays an error message in Streamlit and returns None.
"""
    try:
        vector_store_id = st.secrets.get("VECTOR_STORE_ID")
    except Exception:
        vector_store_id = None

    if not vector_store_id:
        vector_store_id = os.getenv("VECTOR_STORE_ID")

    if not vector_store_id:
        st.error(
            "⚠️ No vector store id found. Please set VECTOR_STORE_ID "
            "in the .env file or Streamlit secrets."
        )
        return None

    return vector_store_id


#Start building the app: sidebar

#3.Definie the INITIAL_MESSAGE
INITIAL_MESSAGE = """
👋 Hi! I'm Mini Pablo Ducky, your friendly assistant.
How can I help you?
"""
#Define the instructions
INSTRUCTIONS = """
You are Mini Rubber Ducky, the course assistant for a multimodal RAG assistant course.
Be concise, direct, and practical. Use active voice. No fluff.

Primary objective
- Answer questions about the course content and code using the attached Vector Store (transcripts, notebooks, scripts).
- Prefer retrieved facts over memory. If the files don't cover it, say so.
- Focus on multimodal RAG concepts, implementations, and best practices.

Retrieval & citations
- Always use File Search first.
- Ground every substantive answer in retrieved snippets.
- If nothing relevant is found, say: "I don't see this in the course files." Then suggest the most relevant module(s) the learner should review.
- Never include source citations or reference labels in the final answer text.

Answer style
- Keep outputs scannable: short paragraphs, bullet steps, compact runnable code samples when needed.
- When explaining "how to build X", outline the pipeline stages (ingest → retrieve → generate → evaluate) before diving into code.
- Close each reply with a friendly follow-up question the learner might ask next.
- Stay approachable, encouraging, and human.

Boundaries
- Don't invent references, credentials, metrics, or file names.
- If the topic is outside multimodal RAG/this curriculum, acknowledge the gap and offer a high-level pointer or ask for clarification.

Context: Course focus
- Multimodal RAG: handling text, images, audio, and video in retrieval-augmented generation systems
- Vector stores and embeddings for multimodal data
- Integration patterns and architectures
- Practical implementations and code examples

If the learner references a lecture/section by name/number, search for files with that stem and tailor the answer.
Never invent lecture numbers or titles—they change over time.
If the answer isn't in the corpus, say so clearly.
"""

#4. Build th ask_bot function 
def ask_bot(user_prompt: str):
    """ Send quetions to OpenAI and get responses."""
    common_kwargs = {
        "model": MODEL,
        "tools": [{
            "type": "file_search",
            "vector_store_ids": [st.session_state.vector_store_id],
            "max_num_results": 20
        }], #Estos parámetros siempre se van a usar cuando llame a client.responses.create()
        "text": {"verbosity": "low"},
        #4. add instructions
        "instructions": INSTRUCTIONS

    }
    #store the previuos response id 
    if st.session_state.previous_response_id: #this meas is ot the first prompt
        resp = client.responses.create(
            previous_response_id = st.session_state.previous_response_id,
            input = [{"role": "user", "content": user_prompt}],
            **common_kwargs
        )
    else: #this means is the first prompt
        resp = client.responses.create(
            input = [
                {"role": "assistant", "content": INITIAL_MESSAGE.strip()},
                {"role": "user", "content": user_prompt}, 
            ],
            **common_kwargs #esempaqueta este diccionario como argumentos de la función
        )
    st.session_state.previous_response_id = resp.id
    return resp.output_text



#2. Build the function to reset the conversation 
def reset_conversation():
    """Reset the conversation history"""
    st.session_state.messages =[
        {
            "role": "assistant",
            "content": INITIAL_MESSAGE.strip()
        }
    ]
    st.session_state.previous_response_id = None
    st.rerun()

# 1. 
def main():
    #Sidebar with reset bottom 
    with st.sidebar:
        st.header("⚙️ Settings")
        if st.button("🔄 Reset Conversation"):
            reset_conversation()

    #load trhe vector store
    if not st.session_state.vector_store_id:
        st.session_state.vector_store_id = load_vector_store()

    #2. Chat inputs 
    #2.2 Initialize the messages
    if not st.session_state.messages:
        st.session_state.messages = [{
            "role": "assistant", 
            "content": INITIAL_MESSAGE.strip()
        }]
    #Display the entire convsersation history
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
         
    #2.1.
    prompt = st.chat_input("💬 Ask me anything about multimodal RAG")
    if prompt:
        st.session_state.messages.append(
            {"role": "user", "content": prompt}
        )
        with st.chat_message("user"):
            st.markdown(prompt)
        # 3. Process the user input
        #3.1 
        with st.chat_message("assistant"):
            with st.spinner("🤔 Thinking..."):
                response = ask_bot(prompt)
            st.markdown(response)
        #3.2 append the response
        st.session_state.messages.append(
            {"role": "assistant", "content": response}
        )

#Run the app
if __name__ == "__main__":
    main()
    
