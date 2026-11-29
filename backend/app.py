# Import required Flask modules
from flask import Flask, jsonify

# Initialize Flask application
app = Flask(__name__)

# Define the home API endpoint
@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "Blood Donation Management System API",
        "status": "Running Successfully"
    })

# Start the Flask development server
if __name__ == "__main__":
    app.run(debug=True)
