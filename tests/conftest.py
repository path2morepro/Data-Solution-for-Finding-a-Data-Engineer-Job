# pytest runs this file first, before all tests
import os

# Fake keys, so a test can never touch my real Azure storage or send a real email
os.environ["AZURE_STORAGE_CONNECTION_STRING"] = "fake"
os.environ["GMAIL_APP_PASSWORD"] = "fake"
os.environ["EMAIL"] = "me@example.com"
