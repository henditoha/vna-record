import os
import datetime
import pydicom
from pydicom.dataset import Dataset, FileDataset
from pydicom.uid import generate_uid, ImplicitVRLittleEndian, UID
from pydicom.encaps import encapsulate
from pynetdicom import AE, StoragePresentationContexts, build_context
import cv2
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

import config_manager

# We load PACS config on demand to ensure we use the latest settings

def convert_to_dicom(image_filepath, patient_context):
    """
    Converts a JPG or BMP file to a DICOM file using patient_context.
    """
    if not os.path.exists(image_filepath):
        raise FileNotFoundError(f"Image not found: {image_filepath}")
        
    filename = os.path.basename(image_filepath)
    name, _ = os.path.splitext(filename)
    dcm_filepath = os.path.join(os.path.dirname(image_filepath), f"{name}.dcm")
    
    # Read image to get shape
    img = cv2.imread(image_filepath)
    if img is None:
        raise ValueError(f"Could not read image: {image_filepath}")
        
    rows, cols, _ = img.shape

    # Create DICOM Dataset
    file_meta = Dataset()
    file_meta.MediaStorageSOPClassUID = '1.2.840.10008.5.1.4.1.1.7' # Secondary Capture
    file_meta.MediaStorageSOPInstanceUID = generate_uid()
    file_meta.TransferSyntaxUID = ImplicitVRLittleEndian

    ds = FileDataset(dcm_filepath, {}, file_meta=file_meta, preamble=b"\0" * 128)
    
    # Add Patient info
    ds.PatientName = patient_context.get('patient_name', 'UNKNOWN')
    ds.PatientID = patient_context.get('patient_id', 'UNKNOWN')
    ds.PatientBirthDate = patient_context.get('patient_birthdate', '')
    ds.PatientSex = patient_context.get('patient_sex', '')
    
    # Add Study/Series info
    ds.StudyInstanceUID = patient_context.get('study_instance_uid', generate_uid())
    ds.SeriesInstanceUID = generate_uid()
    ds.SOPInstanceUID = file_meta.MediaStorageSOPInstanceUID
    ds.SOPClassUID = file_meta.MediaStorageSOPClassUID
    ds.AccessionNumber = patient_context.get('accession_number', '')
    ds.Modality = patient_context.get('modality', 'US')
    
    proc_desc = patient_context.get('procedure_desc', '')
    if proc_desc:
        ds.StudyDescription = proc_desc
        ds.RequestedProcedureDescription = proc_desc
    
    dt = datetime.datetime.now()
    ds.StudyDate = dt.strftime('%Y%m%d')
    ds.StudyTime = dt.strftime('%H%M%S')
    ds.SeriesDate = dt.strftime('%Y%m%d')
    ds.SeriesTime = dt.strftime('%H%M%S')
    ds.ContentDate = dt.strftime('%Y%m%d')
    ds.ContentTime = dt.strftime('%H%M%S')
    
    # Image Pixel info
    ds.SamplesPerPixel = 3
    ds.PhotometricInterpretation = "RGB"
    ds.PlanarConfiguration = 0
    ds.Rows = rows
    ds.Columns = cols
    ds.BitsAllocated = 8
    ds.BitsStored = 8
    ds.HighBit = 7
    ds.PixelRepresentation = 0
    
    # OpenCV loads BGR, convert to RGB for DICOM
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    ds.PixelData = img_rgb.tobytes()
    
    ds.is_little_endian = True
    ds.is_implicit_VR = True
    
    ds.save_as(dcm_filepath)
    
    # Remove original jpg/bmp if requested, but for now we can keep it or delete it.
    # os.remove(image_filepath) 
    
    return dcm_filepath

def convert_video_to_dicom(video_filepath, patient_context):
    """
    Converts an MP4 file to a DICOM Video Photographic Image Storage file.
    Limits video size to max_video_size_mb defined in config.
    """
    if not os.path.exists(video_filepath):
        raise FileNotFoundError(f"Video not found: {video_filepath}")
        
    config = config_manager.load_config()
    max_mb = config.get("dicom", {}).get("max_video_size_mb", 10)
    
    file_size_mb = os.path.getsize(video_filepath) / (1024 * 1024)
    if file_size_mb > max_mb:
        raise ValueError(f"Video file size ({file_size_mb:.1f} MB) exceeds maximum allowed size ({max_mb} MB).")
        
    filename = os.path.basename(video_filepath)
    name, _ = os.path.splitext(filename)
    dcm_filepath = os.path.join(os.path.dirname(video_filepath), f"{name}.dcm")
    
    # Read MP4 metadata using OpenCV
    cap = cv2.VideoCapture(video_filepath)
    if not cap.isOpened():
        raise ValueError(f"Could not open video file: {video_filepath}")
        
    frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    rows = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cols = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    cap.release()
    
    # Create DICOM Dataset
    file_meta = Dataset()
    file_meta.MediaStorageSOPClassUID = UID('1.2.840.10008.5.1.4.1.1.77.1.4.1') # Video Photographic Image Storage
    file_meta.MediaStorageSOPInstanceUID = generate_uid()
    file_meta.TransferSyntaxUID = UID('1.2.840.10008.1.2.4.102') # MPEG-4 AVC/H.264 High Profile / Level 4.1

    ds = FileDataset(dcm_filepath, {}, file_meta=file_meta, preamble=b"\0" * 128)
    
    # Add Patient info
    ds.PatientName = patient_context.get('patient_name', 'UNKNOWN')
    ds.PatientID = patient_context.get('patient_id', 'UNKNOWN')
    ds.PatientBirthDate = patient_context.get('patient_birthdate', '')
    ds.PatientSex = patient_context.get('patient_sex', '')
    
    # Add Study/Series info
    ds.StudyInstanceUID = patient_context.get('study_instance_uid', generate_uid())
    ds.SeriesInstanceUID = generate_uid()
    ds.SOPInstanceUID = file_meta.MediaStorageSOPInstanceUID
    ds.SOPClassUID = file_meta.MediaStorageSOPClassUID
    ds.AccessionNumber = patient_context.get('accession_number', '')
    ds.Modality = patient_context.get('modality', 'US') # Can be 'XC' for external camera, but 'US' is fine
    
    proc_desc = patient_context.get('procedure_desc', '')
    if proc_desc:
        ds.StudyDescription = proc_desc
        ds.RequestedProcedureDescription = proc_desc
    
    dt = datetime.datetime.now()
    ds.StudyDate = dt.strftime('%Y%m%d')
    ds.StudyTime = dt.strftime('%H%M%S')
    ds.SeriesDate = dt.strftime('%Y%m%d')
    ds.SeriesTime = dt.strftime('%H%M%S')
    ds.ContentDate = dt.strftime('%Y%m%d')
    ds.ContentTime = dt.strftime('%H%M%S')
    
    # Video Pixel info
    ds.ImageType = ['ORIGINAL', 'PRIMARY']
    ds.SamplesPerPixel = 3
    ds.PhotometricInterpretation = "YBR_PARTIAL_420"
    ds.PlanarConfiguration = 0
    ds.Rows = rows
    ds.Columns = cols
    ds.BitsAllocated = 8
    ds.BitsStored = 8
    ds.HighBit = 7
    ds.PixelRepresentation = 0
    ds.LossyImageCompression = "01"
    ds.LossyImageCompressionMethod = "ISO_14496_10" # H.264
    
    ds.Manufacturer = "Eka Record"
    
    ds.NumberOfFrames = str(frames)
    ds.CineRate = str(int(fps)) if fps else "30"
    
    # Frame Time in milliseconds
    ds.FrameTime = str(1000.0 / fps) if fps else "33.33"
    
    # Read entire MP4 binary
    with open(video_filepath, 'rb') as f:
        mp4_bytes = f.read()
        
    ds.PixelData = encapsulate([mp4_bytes])
    
    ds.is_little_endian = True
    ds.is_implicit_VR = False # Encapsulated data requires Explicit VR!
    
    ds.save_as(dcm_filepath)
    
    return dcm_filepath

def build_pacs_contexts():
    contexts = []
    for cx in StoragePresentationContexts:
        if cx.abstract_syntax != UID('1.2.840.10008.5.1.4.1.1.77.1.4.1'):
            contexts.append(cx)
        if len(contexts) >= 127:
            break
            
    video_context = build_context(UID('1.2.840.10008.5.1.4.1.1.77.1.4.1'), transfer_syntax=[UID('1.2.840.10008.1.2.4.102')])
    contexts.append(video_context)
    return contexts

def send_dicom_file(assoc, dcm_file):
    try:
        ds = pydicom.dcmread(dcm_file)
        status = assoc.send_c_store(ds)
        
        if status:
            logger.info(f"C-STORE successful for {dcm_file}")
            # Optionally move file to a 'sent' folder
        else:
            logger.error(f"C-STORE failed for {dcm_file}")
    except Exception:
        logger.exception(f"Error processing {dcm_file}")

def send_all_pending_cstore():
    """
    Sends all .dcm files in the images folder to the configured PACS.
    """
    config = config_manager.load_config()
    images_dir = config.get("storage", {}).get("images_dir", "images")
    if not os.path.exists(images_dir):
        logger.info("No images directory found.")
        return
        
    dcm_files = [os.path.join(images_dir, f) for f in os.listdir(images_dir) if f.endswith('.dcm')]
    if not dcm_files:
        logger.info("No DICOM files to send.")
        return
        
    ae = AE(ae_title=b'EKA_RECORD')
    ae.requested_contexts = build_pacs_contexts()
    
    dicom_cfg = config.get("dicom", {})
    pacs_ip = dicom_cfg.get("pacs_ip", "127.0.0.1")
    pacs_port = int(dicom_cfg.get("pacs_port", 4242))
    pacs_aet = dicom_cfg.get("pacs_aet", "ORTHANC").encode('utf-8')
    
    assoc = ae.associate(pacs_ip, pacs_port, ae_title=pacs_aet)
    
    if assoc.is_established:
        for dcm_file in dcm_files:
            send_dicom_file(assoc, dcm_file)
                
        assoc.release()
    else:
        logger.error("Association with PACS rejected or failed.")
