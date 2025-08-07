# pdfworld/app.py
# Import load_dotenv from dotenv to load environment variables from .env file
from dotenv import load_dotenv
load_dotenv() # Call load_dotenv() at the very beginning to load variables





import os
from flask import Flask, request, jsonify, render_template
from werkzeug.utils import secure_filename
# Import functions from your document_processor.py
from document_processor import process_document_and_ask_ai, extract_text_from_file

app = Flask(__name__)
# Configure the folder for temporary file uploads
app.config['UPLOAD_FOLDER'] = 'uploads'
# Set a maximum content length for uploaded files (16 MB in this case)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
# Ensure the uploads directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# This dictionary will store the extracted text of the current document in memory.
# For a personal app, this is fine. For multi-user or larger apps, consider
# a database or a more robust session management.
document_content = {}

@app.route('/')
def index():
    """
    Renders the main HTML page of the application.
    This is the entry point for users accessing the web interface.
    """
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    """
    Handles the file upload POST request from the frontend.
    It saves the file, extracts its text, and stores it in memory.
    """
    # Check if a file was part of the request
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400

    file = request.files['file']

    # Check if a file was selected but has no filename (e.g., empty selection)
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400

    if file:
        # Secure the filename to prevent directory traversal attacks
        filename = secure_filename(file.filename)
        # Construct the full path where the file will be temporarily saved
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        # Save the uploaded file
        file.save(file_path)

        # Get the file extension to determine the parsing method
        file_extension = filename.rsplit('.', 1)[1].lower()
        
        # Call the external function to extract text based on file type
        extracted_text = extract_text_from_file(file_path, file_extension)

        if extracted_text:
            global document_content # Declare intent to modify the global variable
            document_content['text'] = extracted_text # Store the extracted text
            os.remove(file_path) # Clean up the temporary uploaded file
            return jsonify({'message': 'File processed successfully!'}), 200
        else:
            os.remove(file_path) # Clean up if text extraction failed
            return jsonify({'error': 'Failed to extract text from document or unsupported file type.'}), 500
    # Fallback for unexpected scenarios during file upload
    return jsonify({'error': 'Unknown error during file upload.'}), 500

@app.route('/ask', methods=['POST'])
def ask_ai():
    """
    Handles the AI question POST request from the frontend.
    It retrieves the document text and passes it, along with the user's question,
    to the AI processing logic.
    """
    # Ensure a document has been loaded before attempting to ask questions
    if 'text' not in document_content:
        return jsonify({'error': 'No document loaded. Please upload a document first.'}), 400

    # Get the JSON data from the request body
    data = request.get_json()
    user_question = data.get('question', '').strip()

    # Validate if a question was provided
    if not user_question:
        return jsonify({'error': 'No question provided.'}), 400

    # Retrieve the previously extracted document text
    document_text = document_content['text']

    try:
        # Call the external function to interact with the AI model
        ai_response = process_document_and_ask_ai(document_text, user_question)
        # Return the AI's structured response
        return jsonify(ai_response), 200

    except Exception as e:
        # Catch any exceptions during AI interaction and return an error
        print(f"Error in AI interaction: {e}")
        return jsonify({'error': f'Failed to get AI response: {e}'}), 500

if __name__ == '__main__':
    # Run the Flask application.
    # debug=True allows for automatic code reloading and provides more detailed error messages.
    # Set debug=False for production environments.
    app.run(debug=True)