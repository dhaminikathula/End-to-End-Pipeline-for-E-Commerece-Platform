import os
import yaml
from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv()

def load_config():
    with open("config/config.yaml", "r") as file:
        config = yaml.safe_load(file)

    # Replace environment variables manually
    config["database"]["host"] = os.getenv("DB_HOST")
    config["database"]["port"] = os.getenv("DB_PORT")
    config["database"]["name"] = os.getenv("DB_NAME")
    config["database"]["user"] = os.getenv("DB_USER")
    config["database"]["password"] = os.getenv("DB_PASSWORD")

    return config


def get_engine():
    config = load_config()
    db = config["database"]

    return create_engine(
        f"postgresql://{db['user']}:{db['password']}"
        f"@{db['host']}:{db['port']}/{db['name']}"
    )