from requests.auth import HTTPBasicAuth
import base64
import datetime
import requests
from flask import *
import pymysql
import os
from flask_cors import CORS

import logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
CORS(app)

app.config["UPLOAD_FOLDER"] = "static/images"

# sign up api -> create an account


@app.route("/api/signup", methods=["POST"])
def signUp():
    username = request.form["username"]
    email = request.form["email"]
    phone = request.form["phone"]
    password = request.form["password"]

    print(username, email, phone, password)
    # create a connection to the database
    connection = pymysql.connect(host="mysql-quincyj.alwaysdata.net",
                                 user="quincyj", password="modcom2026", database="quincyj_naborly")

    # create a cursor
    cursor = connection.cursor()
    # create sql query
    sql = "insert into users(username,email,phone,password) values(%s,%s,%s,%s)"
    # data to be saved
    data = (username, email, phone, password)
    print(data)

    # execute the query
    cursor.execute(sql, data)
    # save the data in the db
    connection.commit()

    return jsonify({"message": "user signup successfully"})


@app.route("/api/signin", methods=["POST"])
def signin():
    connection = None
    try:
        data = request.json
        username = data.get("username")
        password = data.get("password")

        connection = pymysql.connect(
            host="mysql-quincyj.alwaysdata.net",
            user="quincyj",
            password="modcom2026",
            database="quincyj_naborly",
            cursorclass=pymysql.cursors.DictCursor
        )
        cursor = connection.cursor()

        # Step 1: Use SELECT * to avoid "Unknown Column" errors if we guessed the names wrong
        sql = "SELECT * FROM users WHERE username=%s"
        cursor.execute(sql, (username,))
        user = cursor.fetchone()

        if user and str(user['password']) == str(password):
            # Step 2: Use .get() to prevent crashes if a column (like email) is missing
            # Check if your DB uses 'id', 'user_id', or 'userID'
            user_id = user.get('user_id') or user.get(
                'id') or user.get('userID')

            user_info = {
                "id": user_id,
                "username": user.get('username'),
                # Returns empty string if email column is missing
                "email": user.get('email', '')
            }
            return jsonify(user_info), 200
        else:
            return jsonify({"error": "Invalid username or password"}), 401

    except Exception as e:
        # This returns the ACTUAL database error to your frontend so you can see it
        print(f"Login Error: {str(e)}")
        return jsonify({"error": f"Database error: {str(e)}"}), 500
    finally:
        if connection:
            connection.close()


@app.route("/api/add_item", methods=["POST"])
def add_item():
    item_name = request.form["item_name"]
    item_description = request.form["item_description"]
    item_category = request.form["item_category"]
    item_cost = request.form["item_cost"]
    item_image = request.files["item_image"]
    user_id = request.form.get("user_id")  # Get the user_id sent from React

    image_name = item_image.filename
    file_path = os.path.join(app.config["UPLOAD_FOLDER"], image_name)
    item_image.save(file_path)

    connection = pymysql.connect(host="mysql-quincyj.alwaysdata.net",
                                 user="quincyj", password="modcom2026", database="quincyj_naborly")
    cursor = connection.cursor()

    # Updated SQL to include user_id if your table supports it
    sql = """INSERT INTO product_details 
             (item_name, item_description, item_category, item_cost, item_image, user_id) 
             VALUES (%s, %s, %s, %s, %s, %s)"""
    data = (item_name, item_description, item_category,
            item_cost, image_name, user_id)

    cursor.execute(sql, data)
    connection.commit()
    connection.close()

    return jsonify({"message": "product added successfully"})


@app.route("/api/get_items")
def getitems():
    connection = None
    try:
        connection = pymysql.connect(
            host="mysql-quincyj.alwaysdata.net",
            user="quincyj",
            password="modcom2026",
            database="quincyj_naborly",
            cursorclass=pymysql.cursors.DictCursor
        )
        cursor = connection.cursor()

        # We wrap this in a sub-try to catch specific SQL errors
        try:
            # TRY THIS FIRST: Select only the core columns
            cursor.execute(
                "SELECT item_name, item_description, item_category, item_cost, item_image FROM product_details")
        except:
            # FALLBACK: If the above fails, the table might be empty or structured differently
            cursor.execute("SELECT * FROM product_details")

        products = cursor.fetchall()

        for p in products:
            # Construct the image URL
            # Using .get() prevents crashing if 'item_image' is missing
            img = p.get('item_image', '')
            p['image_url'] = f"https://quincyj.alwaysdata.net/static/images/{img}" if img else "https://via.placeholder.com/200"

        return jsonify(products)
    except Exception as e:
        # This will send the ACTUAL error string back to your browser screen
        return jsonify({"error": str(e), "tip": "Check if user_id column exists in DB"}), 500
    finally:
        if connection:
            connection.close()


@app.route("/api/my_items/<int:user_id>", methods=["GET"])
def get_user_items(user_id):
    connection = None
    try:
        connection = pymysql.connect(
            host="mysql-quincyj.alwaysdata.net",
            user="quincyj",
            password="modcom2026",
            database="quincyj_naborly",
            cursorclass=pymysql.cursors.DictCursor
        )

        with connection.cursor() as cursor:
            # We use %s to prevent SQL Injection
            sql = "SELECT * FROM product_details WHERE user_id = %s"
            cursor.execute(sql, (user_id,))
            user_items = cursor.fetchall()

            for item in user_items:
                if item.get('item_image'):
                    item['image_url'] = f"https://quincyj.alwaysdata.net/static/images/{item['item_image']}"
                else:
                    item['image_url'] = "https://via.placeholder.com/200?text=No+Image"

        return jsonify(user_items), 200
    except Exception as e:
        print(f"Error fetching user items: {e}")
        return jsonify({"error": "Failed to fetch your items"}), 500
    finally:
        if connection:
            connection.close()


@app.route("/api/update_profile", methods=["POST"])
def update_profile():
    connection = None
    try:
        data = request.json
        user_id = data.get("id")
        new_username = data.get("username")
        new_email = data.get("email")

        connection = pymysql.connect(
            host="mysql-quincyj.alwaysdata.net",
            user="quincyj",
            password="modcom2026",
            database="quincyj_naborly",
            cursorclass=pymysql.cursors.DictCursor
        )
        cursor = connection.cursor()

        # Update the user information
        sql = "UPDATE users SET username=%s, email=%s WHERE id=%s"
        cursor.execute(sql, (new_username, new_email, user_id))
        connection.commit()

        return jsonify({"message": "Profile updated successfully!"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        if connection:
            connection.close()

# Mpesa Payment Route/Endpoint


@app.route('/api/mpesa_payment', methods=['POST'])
def mpesa_payment():
    if request.method == 'POST':
        amount = request.form['amount']
        phone = request.form['phone']
        # GENERATING THE ACCESS TOKEN
        # create an account on safaricom daraja
        consumer_key = "GTWADFxIpUfDoNikNGqq1C3023evM6UH"
        consumer_secret = "amFbAoUByPV2rM5A"

        api_URL = "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"  # AUTH URL
        r = requests.get(api_URL, auth=HTTPBasicAuth(
            consumer_key, consumer_secret))

        data = r.json()
        access_token = "Bearer" + ' ' + data['access_token']

        #  GETTING THE PASSWORD
        timestamp = datetime.datetime.today().strftime('%Y%m%d%H%M%S')
        passkey = 'bfb279f9aa9bdbcf158e97dd71a467cd2e0c893059b10f78e6b72ada1ed2c919'
        business_short_code = "174379"
        data = business_short_code + passkey + timestamp
        encoded = base64.b64encode(data.encode())
        password = encoded.decode('utf-8')

        # BODY OR PAYLOAD
        payload = {
            "BusinessShortCode": "174379",
            "Password": "{}".format(password),
            "Timestamp": "{}".format(timestamp),
            "TransactionType": "CustomerPayBillOnline",
            "Amount": "1",  # use 1 when testing
            "PartyA": phone,  # change to your number
            "PartyB": "174379",
            "PhoneNumber": phone,
            "CallBackURL": "https://modcom.co.ke/api/confirmation.php",
            "AccountReference": "account",
            "TransactionDesc": "account"
        }

        # POPULAING THE HTTP HEADER
        headers = {
            "Authorization": access_token,
            "Content-Type": "application/json"
        }

        url = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"  # C2B URL

        response = requests.post(url, json=payload, headers=headers)
        print(response.text)
        return jsonify({"message": "Please Complete Payment in Your Phone and we will deliver in minutes"})


# if __name__ == "__main__":
#     app.run(debug=True)
