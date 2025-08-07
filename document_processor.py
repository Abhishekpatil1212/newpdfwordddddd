import os
from pypdf import PdfReader
from docx import Document
from groq import Groq
import json

# Initialize Groq client.
# It's crucial to set your API key as an environment variable for security:
# export GROQ_API_KEY="your_groq_api_key_here"
# This prevents your API key from being hardcoded in your script.
groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def extract_text_from_pdf(file_path):
    """
    Extracts text content from a PDF file using the pypdf library.
    Handles potential errors during extraction.

    Args:
        file_path (str): The absolute or relative path to the PDF file.

    Returns:
        str: The extracted text content as a single string.
             Returns None if an error occurs during processing.
    """
    try:
        reader = PdfReader(file_path)
        text = ""
        # Iterate through each page and extract text
        for page in reader.pages:
            # Use .extract_text() to get text from the page.
            # Use 'or ""' to handle cases where a page might return None (e.g., empty page).
            text += page.extract_text() or ""
        return text
    except Exception as e:
        # Print the error for debugging purposes
        print(f"Error extracting text from PDF: {e}")
        return None

def extract_text_from_docx(file_path):
    """
    Extracts text content from a DOCX (Word) file using the python-docx library.
    Handles potential errors during extraction.

    Args:
        file_path (str): The absolute or relative path to the DOCX file.

    Returns:
        str: The extracted text content as a single string, with paragraphs separated by newlines.
             Returns None if an error occurs during processing.
    """
    try:
        doc = Document(file_path)
        text = ""
        # Iterate through each paragraph in the document
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\n" # Add a newline after each paragraph
        return text
    except Exception as e:
        # Print the error for debugging purposes
        print(f"Error extracting text from DOCX: {e}")
        return None

def extract_text_from_file(file_path, file_extension):
    """
    A dispatcher function that calls the appropriate text extraction function
    based on the provided file extension.

    Args:
        file_path (str): The path to the file (PDF or DOCX).
        file_extension (str): The lowercase file extension (e.g., 'pdf', 'docx').

    Returns:
        str: The extracted text content.
             Returns None if the file type is unsupported or an extraction error occurs.
    """
    if file_extension == 'pdf':
        return extract_text_from_pdf(file_path)
    elif file_extension == 'docx':
        return extract_text_from_docx(file_path)
    else:
        # Log unsupported file types
        print(f"Unsupported file type for text extraction: {file_extension}")
        return None

def chunk_text(text, max_chunk_size=4000):
    """Splits text into smaller chunks."""
    sentences = text.split('.')
    chunks = []
    current_chunk = ""
    
    for sentence in sentences:
        if len(current_chunk) + len(sentence) < max_chunk_size:
            current_chunk += sentence + "."
        else:
            chunks.append(current_chunk)
            current_chunk = sentence + "."
    
    if current_chunk:
        chunks.append(current_chunk)
    return chunks

def find_relevant_chunk(chunks, question):
    """Finds the most relevant chunk for the question."""
    # Simple relevance scoring based on word overlap
    question_words = set(question.lower().split())
    max_score = 0
    most_relevant_chunk = chunks[0]
    
    for chunk in chunks:
        chunk_words = set(chunk.lower().split())
        score = len(question_words.intersection(chunk_words))
        if score > max_score:
            max_score = score
            most_relevant_chunk = chunk
    
    return most_relevant_chunk

def process_document_and_ask_ai(document_text, user_question):
    """
    Processes the document text and interacts with Groq AI.
    """
    # Chunk the document text
    chunks = chunk_text(document_text)
    
    # Find the most relevant chunk for the question
    relevant_chunk = find_relevant_chunk(chunks, user_question)
    
    # Create a shorter context for the AI
    truncated_text = f"Document excerpt:\n{relevant_chunk}\n\nFull document summary: {chunks[0]}"
    
    system_message = (
        "You are an intelligent document assistant. "
        "Provide a concise answer to the question and a brief summary. "
        "Keep responses short and focused."
    )

    user_message = (
        f"Document:\n{truncated_text}\n\n"
        f"Question: {user_question}\n\n"
        "Provide your response in JSON format with 'answer' and 'summary' keys."
    )

    prompt_messages = [
        {"role": "system", "content": system_message},
        {"role": "user", "content": user_message}
    ]

    try:
        chat_completion = groq_client.chat.completions.create(
            messages=prompt_messages,
            model="llama3-8b-8192",
            response_format={"type": "json_object"},
            max_tokens=2000  # Limit response size
        )

        # Extract the content from the AI's response
        ai_response_content = chat_completion.choices[0].message.content
        # Parse the JSON string received from the AI into a Python dictionary
        response_data = json.loads(ai_response_content)

        # Extract specific fields from the parsed JSON, providing default values if keys are missing
        answer = response_data.get('answer', 'Could not find an answer in the document.')
        summary = response_data.get('summary', 'Could not generate a summary.')

        # Return the extracted information as a dictionary
        return {
            'answer': answer,
            'summary': summary
        }

    except json.JSONDecodeError:
        # Handle cases where the AI's response is not valid JSON
        print(f"AI response was not valid JSON: {ai_response_content}")
        return {'error': 'AI returned an unparseable response. Please try again.'}
    except Exception as e:
        # Handle other potential errors during API communication
        print(f"Error communicating with AI model: {e}")
        return {'error': f'Failed to get AI response: {e}'}