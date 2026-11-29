
# Import required Flask modules
from flask import Flask, jsonify

# Import database connection function
from database import get_db_connection

# Initialize Flask application
app = Flask(__name__)


# Define the home API endpoint
@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "Blood Donation Management System API",
        "status": "Running Successfully"
    })

# Test database connection endpoint
@app.route("/db-check", methods=["GET"])
def db_check():
    connection = get_db_connection()

    if connection is None:
        return jsonify({
            "status": "Failed",
            "message": "Database connection failed"
        }), 500

    try:
        cursor = connection.cursor()
        cursor.execute("SELECT DATABASE()")
        result = cursor.fetchone()

        cursor.close()
        connection.close()

        return jsonify({
            "status": "Success",
            "message": "Database connected successfully",
            "database": result[0]
        })

    except Exception as e:
        connection.close()
        return jsonify({
            "status": "Error",
            "message": str(e)
        }), 500


# Start the Flask development server
if __name__ == "__main__":
    app.run(debug=True)

