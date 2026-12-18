import json
import os
import sys
import logging

logger = logging.getLogger(__name__)

def get_config_path():
    app_data = os.getenv('APPDATA')
    if app_data:
        config_dir = os.path.join(app_data, 'EkaRecord')
    else:
        config_dir = os.path.join(os.path.expanduser('~'), '.ekarecord')
        
    if not os.path.exists(config_dir):
        os.makedirs(config_dir, exist_ok=True)
        
    return os.path.join(config_dir, 'config.json')

CONFIG_FILE = get_config_path()

DEFAULT_CONFIG = {
    "database": {
        "dbname": "redix",
        "user": "redix_user",
        "password": "",
        "host": "127.0.0.1",
        "port": "5432"
    },
    "dicom": {
        "pacs_ip": "127.0.0.1",
        "pacs_port": 4242,
        "pacs_aet": "ORTHANC",
        "max_video_size_mb": 10
    },
    "local": {
        "hospital_name": "Eka Hospital",
        "local_ip": "127.0.0.1",
        "local_port": 104,
        "local_aet": "EKA_RECORD"
    },
    "worklist": {
        "worklist_ip": "0.0.0.0",
        "worklist_port": 2575,
        "worklist_aet": "WORKLIST_SCP"
    },
    "storage": {
        "images_dir": "images",
        "video_dir": "video"
    },
    "appearance": {
        "theme": "dark"
    }
}

def _initialize_config_if_needed():
    if os.path.exists(CONFIG_FILE):
        return
        
    # Try to read the initial config.json from the installation/current directory
    local_config = "config.json"
    if getattr(sys, 'frozen', False):
        local_config = os.path.join(os.path.dirname(sys.executable), "config.json")
        
    if os.path.exists(local_config):
        try:
            with open(local_config, 'r') as f:
                initial_config = json.load(f)
            save_config(initial_config)
            return
        except Exception:
            pass
            
    save_config(DEFAULT_CONFIG)

def _merge_with_defaults(config):
    for section, defaults in DEFAULT_CONFIG.items():
        if section not in config:
            config[section] = defaults
        else:
            for key, val in defaults.items():
                if key not in config[section]:
                    config[section][key] = val
    return config

def load_config():
    _initialize_config_if_needed()
            
    if not os.path.exists(CONFIG_FILE):
        return DEFAULT_CONFIG
        
    try:
        with open(CONFIG_FILE, 'r') as f:
            config = json.load(f)
            return _merge_with_defaults(config)
    except Exception:
        logger.exception("Error loading config")
        return DEFAULT_CONFIG

def save_config(config):
    try:
        with open(CONFIG_FILE, 'w') as f:
            json.dump(config, f, indent=4)
        return True
    except Exception:
        logger.exception("Error saving config")
        return False
