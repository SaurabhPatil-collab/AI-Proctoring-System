import datetime
import os

# Folder where logs will be stored
LOG_FOLDER = "logs"
LOG_FILE = os.path.join(LOG_FOLDER, "violations.log")

# Create logs folder if it doesn't exist
if not os.path.exists(LOG_FOLDER):
    os.makedirs(LOG_FOLDER)

def log_violation(message):
    with open(LOG_FILE, "a") as file:
        time = datetime.datetime.now()
        file.write(f"{time} : {message}\n")