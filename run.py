# • app start karna
# • create_app call karna
# • server run karna

from app import createApp

app = createApp()
if __name__ == "__main__":
    app.run(debug=app.config.get("DEBUG", False), host="0.0.0.0", port=5000)
