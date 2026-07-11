from flask import Flask, render_template, request, redirect, send_file
import joblib
import pandas as pd
import sqlite3

app = Flask(__name__)

# Load trained model and encoder
model = joblib.load("fraud_detection_model.pkl")
encoder = joblib.load("label_encoder.pkl")


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/predict", methods=["POST"])
def predict():

    step = float(request.form["step"])
    transaction_type = request.form["type"]
    amount = float(request.form["amount"])
    oldbalanceOrg = float(request.form["oldbalanceOrg"])
    newbalanceOrig = float(request.form["newbalanceOrig"])
    oldbalanceDest = float(request.form["oldbalanceDest"])
    newbalanceDest = float(request.form["newbalanceDest"])
    isFlaggedFraud = int(request.form["isFlaggedFraud"])


    # Encode transaction type
    transaction_type_encoded = encoder.transform([transaction_type])[0]


    # Create dataframe
    data = pd.DataFrame([[
        step,
        transaction_type_encoded,
        amount,
        oldbalanceOrg,
        newbalanceOrig,
        oldbalanceDest,
        newbalanceDest,
        isFlaggedFraud

    ]],
    columns=[
        "step",
        "type",
        "amount",
        "oldbalanceOrg",
        "newbalanceOrig",
        "oldbalanceDest",
        "newbalanceDest",
        "isFlaggedFraud"
    ])


    # Prediction
    prediction = model.predict(data)[0]
    probability = model.predict_proba(data)[0][1]


    if prediction == 1:
        result = "Fraud Transaction"
    else:
        result = "Legitimate Transaction"


    # Risk calculation
    if probability >= 0.70:

        risk = "High Risk"
        recommendation = "Freeze the transaction immediately and perform a manual investigation."


    elif probability >= 0.30:

        risk = "Medium Risk"
        recommendation = "Verify customer identity before approving the transaction."


    else:

        risk = "Low Risk"
        recommendation = "Transaction appears legitimate and can be processed."



    # Save into database
    conn = sqlite3.connect("fraud.db")
    cursor = conn.cursor()


    cursor.execute("""
        INSERT INTO predictions
        (step, type, amount, prediction, probability, risk)
        VALUES (?, ?, ?, ?, ?, ?)
    """,
    (
        step,
        transaction_type,
        amount,
        result,
        round(probability * 100, 2),
        risk
    ))


    conn.commit()
    conn.close()



    return render_template(
        "result.html",
        result=result,
        probability=round(probability * 100, 2),
        risk=risk,
        recommendation=recommendation
    )



# ---------------- HISTORY ----------------

@app.route("/history")
def history():

    search = request.args.get("search", "")
    filter_type = request.args.get("filter", "")


    conn = sqlite3.connect("fraud.db")
    cursor = conn.cursor()


    query = "SELECT * FROM predictions WHERE 1=1"
    values = []


    if search:

        query += " AND type LIKE ?"
        values.append("%" + search + "%")


    if filter_type:

        query += " AND prediction = ?"
        values.append(filter_type)


    query += " ORDER BY id DESC"


    cursor.execute(query, values)

    rows = cursor.fetchall()


    conn.close()


    return render_template(
        "history.html",
        rows=rows
    )



# ---------------- DASHBOARD ----------------

@app.route("/dashboard")
def dashboard():

    conn = sqlite3.connect("fraud.db")
    cursor = conn.cursor()


    cursor.execute("SELECT COUNT(*) FROM predictions")
    total = cursor.fetchone()[0]


    cursor.execute("""
        SELECT COUNT(*)
        FROM predictions
        WHERE prediction='Fraud Transaction'
    """)

    fraud = cursor.fetchone()[0]



    cursor.execute("""
        SELECT COUNT(*)
        FROM predictions
        WHERE prediction='Legitimate Transaction'
    """)

    legitimate = cursor.fetchone()[0]


    conn.close()



    if total > 0:

        fraud_percentage = round((fraud / total) * 100, 2)

    else:

        fraud_percentage = 0



    return render_template(
        "dashboard.html",
        total=total,
        fraud=fraud,
        legitimate=legitimate,
        fraud_percentage=fraud_percentage
    )



# ---------------- DELETE ----------------

@app.route("/delete/<int:id>")
def delete_prediction(id):

    conn = sqlite3.connect("fraud.db")
    cursor = conn.cursor()


    cursor.execute(
        "DELETE FROM predictions WHERE id=?",
        (id,)
    )


    conn.commit()
    conn.close()


    return redirect("/history")

@app.route("/download_pdf")
def download_pdf():

    from reportlab.platypus import SimpleDocTemplate, Table, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet


    file_name = "fraud_prediction_report.pdf"


    conn = sqlite3.connect("fraud.db")
    cursor = conn.cursor()


    cursor.execute("""
        SELECT *
        FROM predictions
        ORDER BY id DESC
    """)


    rows = cursor.fetchall()

    conn.close()


    pdf = SimpleDocTemplate(file_name)


    elements = []

    styles = getSampleStyleSheet()


    title = Paragraph(
        "Fraud Detection Prediction Report",
        styles["Title"]
    )

    elements.append(title)

    elements.append(Spacer(1,20))


    table_data = [

        [
            "ID",
            "Step",
            "Type",
            "Amount",
            "Prediction",
            "Probability",
            "Risk"
        ]

    ]


    for row in rows:

        table_data.append([

            row[0],
            row[1],
            row[2],
            row[3],
            row[4],
            str(row[5]) + "%",
            row[6]

        ])



    table = Table(table_data)


    elements.append(table)


    pdf.build(elements)


    return send_file(
        file_name,
        as_attachment=True
    )

if __name__ == "__main__":
    app.run(debug=True)