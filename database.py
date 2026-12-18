import psycopg
from psycopg.rows import dict_row
import json
import logging
import os
import hashlib
from werkzeug.security import generate_password_hash, check_password_hash

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

import config_manager

# We will load DB_CONFIG inside get_connection to ensure it's always up-to-date


def get_connection():
    """Establish a connection to the PostgreSQL database."""
    try:
        config = config_manager.load_config()
        db_cfg = config.get("database", {})
        
        # Fallback to environment variable for password if empty
        db_password = db_cfg.get('password', '')
        if not db_password:
            db_password = os.environ.get('DB_PASSWORD', '')
            
        conn = psycopg.connect(
            dbname=db_cfg.get('dbname', 'redix'),
            user=db_cfg.get('user', 'redix_user'),
            password=db_password,
            host=db_cfg.get('host', '127.0.0.1'),
            port=db_cfg.get('port', '5432')
        )
        return conn
    except Exception:
        logger.exception("Error connecting to database")
        return None

def setup_database():
    """Setup the database schema, especially the users table."""
    conn = get_connection()
    if not conn:
        logger.error("Could not connect to database during setup.")
        return
        
    create_users_table = """
    CREATE TABLE IF NOT EXISTS public.users ( 
        user_id serial4 NOT NULL, 
        username varchar(50) NOT NULL, 
        email varchar(100) NULL, 
        password_hash varchar(255) NOT NULL, 
        full_name varchar(100) NULL, 
        "role" varchar(50) DEFAULT 'viewer'::character varying NULL, 
        is_active bool DEFAULT true NULL, 
        created_at timestamp DEFAULT CURRENT_TIMESTAMP NULL, 
        last_login timestamp NULL, 
        last_activity timestamptz DEFAULT now() NULL, 
        updated_at timestamptz NULL, 
        CONSTRAINT users_pkey PRIMARY KEY (user_id), 
        CONSTRAINT users_username_key UNIQUE (username)
    );
    """
    
    try:
        with conn.cursor() as cur:
            cur.execute(create_users_table)
            
            # Check if default admin exists
            cur.execute("SELECT user_id FROM public.users WHERE username = 'admin'")
            if not cur.fetchone():
                admin_hash = generate_password_hash('Admin_Init_Pass_99!')
                cur.execute(
                    "INSERT INTO public.users (username, password_hash, role) VALUES (%s, %s, %s)",
                    ('admin', admin_hash, 'admin')
                )
                
            # Check if default user exists
            cur.execute("SELECT user_id FROM public.users WHERE username = 'user'")
            if not cur.fetchone():
                user_hash = generate_password_hash('User_Init_Pass_99!')
                cur.execute(
                    "INSERT INTO public.users (username, password_hash, role) VALUES (%s, %s, %s)",
                    ('user', user_hash, 'user')
                )
            
            conn.commit()
    except Exception:
        logger.exception("Error setting up database")
        conn.rollback()
    finally:
        conn.close()

def authenticate_user(username, password):
    """Authenticate a user and return their role if successful, else None."""
    conn = get_connection()
    if not conn:
        return None
        
    try:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute("SELECT password_hash, role FROM public.users WHERE username = %s AND is_active = true", (username,))
            user_record = cur.fetchone()
            
            if user_record:
                if check_password_hash(user_record['password_hash'], password):
                    # Update last_login
                    cur.execute("UPDATE public.users SET last_login = CURRENT_TIMESTAMP WHERE username = %s", (username,))
                    conn.commit()
                    return user_record['role']
            return None
    except Exception:
        logger.exception("Error authenticating user")
        return None
    finally:
        conn.close()

def fetch_worklist(search_query="", limit=100, offset=0):
    """Fetch pending items from the worklist with optional search and pagination."""
    conn = get_connection()
    if not conn:
        return []
    
    try:
        with conn.cursor(row_factory=dict_row) as cur:
            query = """
                SELECT 
                    worklist_prkey, patient_id, patient_name, patient_birthdate, patient_sex,
                    accession_number, study_instance_uid, modality, scheduled_procedure_step_description
                FROM public.worklist
            """
            params = []
            
            if search_query:
                query += """
                    WHERE patient_name ILIKE %s 
                       OR patient_id ILIKE %s 
                       OR accession_number ILIKE %s 
                       OR scheduled_procedure_step_description ILIKE %s
                """
                like_term = f"%{search_query}%"
                params.extend([like_term, like_term, like_term, like_term])
                
            query += " ORDER BY start_date DESC, start_time DESC LIMIT %s OFFSET %s"
            params.extend([limit, offset])
            
            cur.execute(query, params)
            return cur.fetchall()
    except Exception:
        logger.exception("Error fetching worklist")
        return []
    finally:
        conn.close()

def delete_image(image_prkey):
    """Delete an image record from the database."""
    conn = get_connection()
    if not conn:
        return False
        
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM public.image WHERE image_prkey = %s", (image_prkey,))
            conn.commit()
            return True
    except Exception:
        conn.rollback()
        logger.exception("Error deleting image")
        return False
    finally:
        conn.close()

def insert_worklist_item(data):
    """Insert a new item into the worklist."""
    conn = get_connection()
    if not conn:
        return False
    
    try:
        with conn.cursor() as cur:
            columns = list(data.keys())
            values = [data[column] for column in columns]
            
            update_cols = [c for c in columns if c != 'accession_number']
            update_clause = ', '.join([f"{c} = EXCLUDED.{c}" for c in update_cols])
            
            insert_statement = f"""
                INSERT INTO public.worklist ({', '.join(columns)})
                VALUES ({', '.join(['%s'] * len(columns))})
                ON CONFLICT (accession_number)
                DO UPDATE SET {update_clause}
            """
            cur.execute(insert_statement, values)
            conn.commit()
            return True
    except Exception:
        conn.rollback()
        logger.exception("Error inserting into worklist")
        return False
    finally:
        conn.close()

def update_worklist_item(worklist_prkey, data):
    """Update an existing worklist item."""
    conn = get_connection()
    if not conn:
        return False
        
    try:
        with conn.cursor() as cur:
            set_clauses = []
            values = []
            for col, val in data.items():
                set_clauses.append(f"{col} = %s")
                values.append(val)
                
            values.append(worklist_prkey)
            
            update_stmt = f"UPDATE public.worklist SET {', '.join(set_clauses)} WHERE worklist_prkey = %s"
            cur.execute(update_stmt, values)
            conn.commit()
            return True
    except Exception:
        conn.rollback()
        logger.exception("Error updating worklist item")
        return False
    finally:
        conn.close()

def insert_patient_if_not_exists(data):
    """Insert patient into the patient table if they don't exist, and return patient_prkey."""
    conn = get_connection()
    if not conn:
        return None

    try:
        with conn.cursor(row_factory=dict_row) as cur:
            # Check if exists by patient_id
            cur.execute("SELECT patient_prkey FROM public.patient WHERE patient_id = %s", (data.get('patient_id'),))
            result = cur.fetchone()
            if result:
                return result['patient_prkey']
            
            # Insert if not exists
            cur.execute("""
                INSERT INTO public.patient (patient_id, patient_name, patient_birthdate, patient_sex, patient_path)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING patient_prkey
            """, (
                data.get('patient_id'),
                data.get('patient_name'),
                data.get('patient_birthdate'),
                data.get('patient_sex'),
                data.get('patient_path', '')
            ))
            patient_prkey = cur.fetchone()['patient_prkey']
            conn.commit()
            return patient_prkey
    except Exception:
        conn.rollback()
        logger.exception("Error inserting patient")
        return None
    finally:
        conn.close()

def insert_study(data):
    """Insert a new study record."""
    conn = get_connection()
    if not conn:
        return None
        
    try:
        with conn.cursor(row_factory=dict_row) as cur:
            columns = data.keys()
            values = [data[column] for column in columns]
            
            insert_statement = f"""
                INSERT INTO public.study ({', '.join(columns)})
                VALUES ({', '.join(['%s'] * len(columns))})
                RETURNING study_prkey
            """
            cur.execute(insert_statement, values)
            study_prkey = cur.fetchone()['study_prkey']
            conn.commit()
            return study_prkey
    except Exception:
        conn.rollback()
        logger.exception("Error inserting study")
        return None
    finally:
        conn.close()

def insert_series(data):
    """Insert a new series record."""
    conn = get_connection()
    if not conn:
        return None
        
    try:
        with conn.cursor(row_factory=dict_row) as cur:
            columns = data.keys()
            values = [data[column] for column in columns]
            
            insert_statement = f"""
                INSERT INTO public.series ({', '.join(columns)})
                VALUES ({', '.join(['%s'] * len(columns))})
                RETURNING series_prkey
            """
            cur.execute(insert_statement, values)
            series_prkey = cur.fetchone()['series_prkey']
            conn.commit()
            return series_prkey
    except Exception:
        conn.rollback()
        logger.exception("Error inserting series")
        return None
    finally:
        conn.close()

def insert_image(data):
    """Insert a new image record."""
    conn = get_connection()
    if not conn:
        return None
        
    try:
        with conn.cursor(row_factory=dict_row) as cur:
            # Handle JSONB
            if 'dicom_metadata' in data and isinstance(data['dicom_metadata'], dict):
                data['dicom_metadata'] = json.dumps(data['dicom_metadata'])
                
            columns = data.keys()
            values = [data[column] for column in columns]
            
            insert_statement = f"""
                INSERT INTO public.image ({', '.join(columns)})
                VALUES ({', '.join(['%s'] * len(columns))})
                RETURNING image_prkey
            """
            cur.execute(insert_statement, values)
            image_prkey = cur.fetchone()['image_prkey']
            conn.commit()
            return image_prkey
    except Exception:
        conn.rollback()
        logger.exception("Error inserting image")
        return None
    finally:
        conn.close()

def fetch_studies(search_query="", limit=100, offset=0):
    """Fetch studies with optional search and pagination."""
    conn = get_connection()
    if not conn:
        return []
        
    try:
        with conn.cursor(row_factory=dict_row) as cur:
            query = """
                SELECT 
                    s.study_prkey, s.study_date, s.study_time, s.study_description, s.study_instance_uid,
                    p.patient_name, p.patient_id, p.patient_sex, p.patient_birthdate,
                    (SELECT accession_number FROM public.worklist WHERE patient_id = p.patient_id LIMIT 1) as accession_number
                FROM public.study s
                JOIN public.patient p ON s.patient_prkey = p.patient_prkey
            """
            params = []
            
            if search_query:
                query += """
                    WHERE p.patient_name ILIKE %s 
                       OR p.patient_id ILIKE %s 
                       OR s.study_description ILIKE %s
                       OR (SELECT accession_number FROM public.worklist WHERE patient_id = p.patient_id LIMIT 1) ILIKE %s
                """
                like_term = f"%{search_query}%"
                params.extend([like_term, like_term, like_term, like_term])
                
            query += " ORDER BY s.study_prkey DESC LIMIT %s OFFSET %s"
            params.extend([limit, offset])
            
            cur.execute(query, params)
            return cur.fetchall()
    except Exception:
        logger.exception("Error fetching studies")
        return []
    finally:
        if conn: conn.close()

def fetch_images_for_study(study_prkey):
    """Fetch all images linked to a study."""
    conn = get_connection()
    if not conn:
        return []
        
    try:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute("""
                SELECT i.* 
                FROM public.image i
                JOIN public.series s ON i.series_prkey = s.series_prkey
                WHERE s.study_prkey = %s
                ORDER BY i.image_prkey ASC
            """, (study_prkey,))
            return cur.fetchall()
    except Exception:
        logger.exception("Error fetching images for study")
        return []
    finally:
        if conn: conn.close()
