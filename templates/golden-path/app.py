from flask import Flask, jsonify

app = Flask(__name__)

@app.route("/health")
def health():
    return jsonify({
        "status": "healthy",
        "service": "payment-gateway",
        "tier": "standard",
        "greenpath_enabled": True
    })

@app.route("/charge", methods=["POST"])
def charge():
    return jsonify({
        "status": "success",
        "transaction_id": "tx_demo_12345",
        "amount_usd": 49.99
    })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
