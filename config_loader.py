# config_loader.py
import yaml
import os

def load_config():
    cfg_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config", "settings.yaml")
    with open(cfg_path, "r") as f:
        config = yaml.safe_load(f)
    return config