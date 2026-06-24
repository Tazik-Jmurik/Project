import os
import qrcode
from PIL import Image
import cv2
import numpy as np

try:
    from pyzbar.pyzbar import decode
    PYZBAR_AVAILABLE = True
except ImportError:
    PYZBAR_AVAILABLE = False


class QRService:
    """Service for generating and decoding QR codes"""

    @staticmethod
    def generate_qr(data, output_path, filename):
        """Generate a QR code image and save to file"""
        os.makedirs(output_path, exist_ok=True)
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_H,
            box_size=10,
            border=4,
        )
        qr.add_data(data)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        filepath = os.path.join(output_path, filename)
        img.save(filepath)
        return filepath

    @staticmethod
    def generate_qr_bytes(data):
        """Generate QR code and return as bytes"""
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_H,
            box_size=10,
            border=4,
        )
        qr.add_data(data)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        return img

    @staticmethod
    def decode_qr_from_image(image_path):
        """Decode QR code from an image file"""
        if not PYZBAR_AVAILABLE:
            return None

        try:
            img = cv2.imread(image_path)
            if img is None:
                return None
            
            # Convert to grayscale
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # Decode
            decoded_objects = decode(gray)
            
            results = []
            for obj in decoded_objects:
                data = obj.data.decode('utf-8')
                results.append(data)
            
            return results if results else None
        except Exception as e:
            print(f"QR decode error: {e}")
            return None

    @staticmethod
    def decode_qr_from_directory(directory_path):
        """Decode all QR codes from images in a directory"""
        if not os.path.isdir(directory_path):
            return None
        
        supported_formats = ('.png', '.jpg', '.jpeg', '.tiff', '.tif', '.bmp')
        results = {}
        
        for filename in os.listdir(directory_path):
            if filename.lower().endswith(supported_formats):
                filepath = os.path.join(directory_path, filename)
                decoded = QRService.decode_qr_from_image(filepath)
                if decoded:
                    results[filename] = decoded
        
        return results

    @staticmethod
    def decode_qr_from_pil_image(pil_image):
        """Decode QR code from a PIL Image"""
        if not PYZBAR_AVAILABLE:
            return None
        
        try:
            # Convert PIL to OpenCV
            open_cv_image = np.array(pil_image)
            if open_cv_image.shape[-1] == 4:  # RGBA -> RGB
                open_cv_image = cv2.cvtColor(open_cv_image, cv2.COLOR_RGBA2BGR)
            else:
                open_cv_image = cv2.cvtColor(open_cv_image, cv2.COLOR_RGB2BGR)
            
            gray = cv2.cvtColor(open_cv_image, cv2.COLOR_BGR2GRAY)
            decoded_objects = decode(gray)
            
            results = []
            for obj in decoded_objects:
                data = obj.data.decode('utf-8')
                results.append(data)
            
            return results if results else None
        except Exception as e:
            print(f"QR decode error from PIL: {e}")
            return None

    @staticmethod
    def get_qr_data_from_parcel(parcel):
        """Generate QR code data string for a parcel"""
        # Format: TRACK|DELIVERY_NUMBER|SENDER|RECIPIENT|DATE
        track = parcel['track_number'] if parcel['track_number'] else ''
        delivery_num = parcel['delivery_number'] if parcel['delivery_number'] else ''
        sender = parcel['sender_name'] if parcel['sender_name'] else ''
        recipient = parcel['recipient_name'] if parcel['recipient_name'] else ''
        date = parcel['prepared_date'] if parcel['prepared_date'] else parcel['local_office_delivery_date'] if parcel['local_office_delivery_date'] else ''
        
        return f"TRACK:{track}|DELIVERY:{delivery_num}|SENDER:{sender}|RECIPIENT:{recipient}|DATE:{date}"