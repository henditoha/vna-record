import hl7
import datetime

msg = "MSH|^~\\&|ORTHANC|RUMAHSAKITQU|DCMROUTER|SATUSEHAT|20260821140432||ORM^O01|6722825474028382563z56243|P|2.4|||AL|NE\rPID|1||0030038186^^^^MR^^^||C Arm^Testing^^^Ms^^L||20000202|F|||||00000^ORN^CP^^^^^^P~^NET^Internet^carm@gmail.com^^^^^\"||||||||||||||||||||20260821140432|1000^^ISO\rPV1|1|O|KDENTAL^^^KDENTAL|||^^^KDENTAL|DR0005897^drg. Purwono^^^^^^^^^^^DN|||KDENTAL|||||||DR90005897^drg. Purwono^^^^^^^^^^^DN||O040016105^^^^VN||||||||||||||||||||1000|||||20260821140432||||||\rORC|NW|4520925/951||R050019^^^ISO|NW||1^^^20260821140432^^NORM||20250123140432|||DR0005897^drg. Purwono^^^^^^^^^^^DN~KS/744/2024^^^^^^^^^^^^PRN|||20260821140432||KDENTAL^Dental: Dentistry Clinic|||||||Perum Taman RT 001 RW 016 Kel. Karang Kec. Cimahi^^^^\rOBR|1|4520925/951||USG402_E^USG ABDOMEN^JAWARALITE||||||||||||DR0005897^drg. Purwono^^^^^^^^^^^DN~KS/744/2024^^^^^^^^^^^^PRN||||||||US|||1^^^20260821140432^^NORM\rOBX|1|TX|FORM^Keterangan Klinis^JAWARALITE||impactedd||||||F||||||COM\r"

try:
    parsed = hl7.parse(msg)
    msh = parsed.segment('MSH')
    msg_type = msh[9][0] if len(msh) > 9 else ''
    
    print(f"msg_type: {msg_type}")
    
    sending_app = str(msh[3]) if len(msh) > 3 else 'UNKNOWN'
    sending_fac = str(msh[4]) if len(msh) > 4 else 'UNKNOWN'
    msg_control_id = str(msh[10]) if len(msh) > 10 else '12345'
    
    print(f"sending_app: {sending_app}")
    print(f"msg_control_id: {msg_control_id}")
    
except Exception as e:
    print(f"Error: {e}")
