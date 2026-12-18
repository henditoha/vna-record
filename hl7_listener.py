import socketserver
import hl7
import logging
import threading
import database
import datetime
import config_manager
from signals import global_signals

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

HL7_PORT = 2575 # Configurable port

def get_component(segment, index, comp_index=0, default=''):
    if len(segment) > index:
        val = str(segment[index])
        if val:
            parts = val.split('^')
            if len(parts) > comp_index:
                return parts[comp_index].strip()
            return parts[0].strip()
    return default
    
class HL7RequestHandler(socketserver.BaseRequestHandler):
    def handle(self):
        logger.debug(f"=== New connection from {self.client_address} ===")
        try:
            # Read MLLP block (0x0B starts, 0x1C 0x0D ends)
            data = b""
            while True:
                chunk = self.request.recv(4096)
                if not chunk:
                    logger.debug("Client disconnected or sent empty chunk.")
                    break
                data += chunk
                if b"\x1c\x0d" in data:
                    logger.debug("Found MLLP end block \\x1c\\x0d")
                    break
            
            if not data:
                logger.debug("No data received. Closing connection.")
                return
                
            logger.debug(f"RAW Data received (length {len(data)}): {data}")
            
            # Strip MLLP characters
            hl7_message = data.strip(b'\x0b\x1c\x0d').decode('utf-8', errors='replace')
            logger.debug(f"Decoded HL7 message:\n{hl7_message}")
            
            parsed = hl7.parse(hl7_message)
            msh = parsed.segment('MSH')
            msg_type = str(msh[9]) if len(msh) > 9 else ''
            
            logger.debug(f"Message Type parsed as: {msg_type}")
            
            if 'ORM' in msg_type:
                logger.debug("Processing ORM message...")
                self.process_orm(parsed)
                
            # Send ACK (Application Accept)
            sending_app = str(msh[3]) if len(msh) > 3 else 'UNKNOWN'
            sending_fac = str(msh[4]) if len(msh) > 4 else 'UNKNOWN'
            msg_control_id = str(msh[10]) if len(msh) > 10 else '12345'
            
            dt_now = datetime.datetime.now().strftime('%Y%m%d%H%M%S')
            ack_msh = f"MSH|^~\\&|EKA_RECORD|EKA_HOSPITAL|{sending_app}|{sending_fac}|{dt_now}||ACK|{msg_control_id}|P|2.3"
            ack_msa = f"MSA|AA|{msg_control_id}"
            ack_hl7 = f"{ack_msh}\r{ack_msa}\r"
            
            logger.debug(f"Generated ACK HL7 string:\n{ack_hl7}")
            
            # Form MLLP ACK
            response = b'\x0b' + ack_hl7.encode('utf-8') + b'\x1c\x0d'
            logger.debug(f"Sending MLLP response (length {len(response)}): {response}")
            
            self.request.sendall(response)
            logger.debug("=== Response sent successfully ===")
            
        except Exception:
            logger.exception("FATAL Error handling HL7 message in handle()")

    def process_orm(self, parsed):
        try:
            pid = parsed.segment('PID')
            obr = parsed.segment('OBR')
            
            patient_id = get_component(pid, 3, 0)
            
            name_raw = str(pid[5]) if len(pid) > 5 else ''
            patient_name = ' '.join([p.strip() for p in name_raw.split('^') if p.strip()]) or 'UNKNOWN'
            
            patient_birthdate = get_component(pid, 7, 0)
            patient_sex = get_component(pid, 8, 0)
            
            accession_number = get_component(obr, 2, 0)
            if not accession_number:
                accession_number = get_component(obr, 3, 0)
                
            modality = get_component(obr, 24, 0)
            procedure_desc = get_component(obr, 4, 1)
            
            worklist_data = {
                "patient_id": patient_id,
                "patient_name": patient_name,
                "patient_birthdate": patient_birthdate,
                "patient_sex": patient_sex,
                "accession_number": accession_number,
                "modality": modality,
                "scheduled_procedure_step_description": procedure_desc,
                "start_date": datetime.datetime.now().strftime("%Y%m%d"),
                "start_time": datetime.datetime.now().strftime("%H%M%S")
            }
            
            success = database.insert_worklist_item(worklist_data)
            if success:
                logger.info(f"Inserted ORM for patient {patient_name} into worklist.")
                global_signals.hl7_data_received.emit(patient_name)
            else:
                logger.error("Failed to insert ORM into worklist.")
                
        except Exception:
            logger.exception("Error processing ORM")

def start_hl7_listener():
    config = config_manager.load_config()
    wl_cfg = config.get("worklist", {})
    hl7_ip = wl_cfg.get("worklist_ip", "0.0.0.0")
    hl7_port = int(wl_cfg.get("worklist_port", 2575))
    
    server = socketserver.TCPServer((hl7_ip, hl7_port), HL7RequestHandler)
    # Allows address reuse
    server.allow_reuse_address = True
    logger.info(f"Starting HL7/Worklist receiver on {hl7_ip}:{hl7_port}...")
    
    # Run in background thread
    t = threading.Thread(target=server.serve_forever)
    t.daemon = True
    t.start()
    return server

if __name__ == "__main__":
    start_hl7_listener()
    # Keep main thread alive if run directly
    import time
    while True:
        time.sleep(1)
