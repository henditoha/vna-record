import logging
from psycopg.rows import dict_row
from database import get_connection

logger = logging.getLogger(__name__)

def fetch_studies():
    """Fetch all studies with patient information."""
    conn = get_connection()
    if not conn:
        return []
        
    try:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute("""
                SELECT 
                    s.study_prkey, s.study_date, s.study_time, s.study_description,
                    p.patient_name, p.patient_id, p.patient_sex
                FROM public.study s
                JOIN public.patient p ON s.patient_prkey = p.patient_prkey
                ORDER BY s.study_prkey DESC
            """)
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
