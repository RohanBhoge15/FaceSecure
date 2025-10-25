"""
Encryption Module
Handles file encryption and decryption using AES-256 (Fernet)
Provides secure key generation and management
"""

import os
import hashlib
from cryptography.fernet import Fernet
import base64
from database.config import Config
import logging

# Try to import PBKDF2 with fallback for different cryptography versions
try:
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2
    from cryptography.hazmat.backends import default_backend
    PBKDF2_AVAILABLE = True
except (ImportError, AttributeError):
    PBKDF2_AVAILABLE = False

logger = logging.getLogger(__name__)


class FileEncryption:
    """File encryption and decryption handler"""
    
    def __init__(self):
        self.config = Config
        self.encryption_config = Config.ENCRYPTION
    
    def generate_key(self, password=None, salt=None):
        """
        Generate encryption key using PBKDF2 or fallback method
        
        Args:
            password: Optional password (generated if not provided)
            salt: Optional salt (generated if not provided)
            
        Returns:
            tuple: (key, salt)
        """
        try:
            # Generate salt if not provided
            if salt is None:
                salt = os.urandom(self.encryption_config['salt_length'])
            
            # Generate password if not provided
            if password is None:
                password = os.urandom(32)
            elif isinstance(password, str):
                password = password.encode()
            
            # Try to use PBKDF2 if available
            if PBKDF2_AVAILABLE:
                try:
                    kdf = PBKDF2(
                        algorithm=hashes.SHA256(),
                        length=32,
                        salt=salt,
                        iterations=self.encryption_config['iterations'],
                        backend=default_backend()
                    )
                    key = base64.urlsafe_b64encode(kdf.derive(password))
                    return key, salt
                except Exception as pbkdf2_error:
                    logger.warning(f"PBKDF2 failed, using fallback: {pbkdf2_error}")
            
            # Fallback: Use hashlib for key derivation
            key_material = password + salt
            for _ in range(self.encryption_config['iterations']):
                key_material = hashlib.sha256(key_material).digest()
            
            key = base64.urlsafe_b64encode(key_material[:32])
            return key, salt
            
        except Exception as e:
            logger.error(f"Error generating encryption key: {e}")
            return None, None
    
    def encrypt_file(self, file_path, output_path=None):
        """
        Encrypt a file using Fernet (AES-256)
        
        Args:
            file_path: Path to file to encrypt
            output_path: Optional output path (generated if not provided)
            
        Returns:
            dict with encryption results
        """
        try:
            # Validate file exists
            if not os.path.exists(file_path):
                return {
                    'success': False,
                    'message': 'File not found',
                    'encrypted_path': None,
                    'key': None,
                    'salt': None
                }
            
            # Check file size
            file_size = os.path.getsize(file_path)
            max_size = self.config.MAX_CONTENT_LENGTH
            
            if file_size > max_size:
                return {
                    'success': False,
                    'message': f'File too large ({file_size} bytes > {max_size} bytes)',
                    'encrypted_path': None,
                    'key': None,
                    'salt': None
                }
            
            # Generate encryption key and salt
            key, salt = self.generate_key()
            
            if key is None:
                return {
                    'success': False,
                    'message': 'Failed to generate encryption key',
                    'encrypted_path': None,
                    'key': None,
                    'salt': None
                }
            
            # Create Fernet cipher
            cipher = Fernet(key)
            
            # Read file data
            with open(file_path, 'rb') as f:
                file_data = f.read()
            
            # Encrypt data
            encrypted_data = cipher.encrypt(file_data)
            
            # Determine output path
            if output_path is None:
                base_name = os.path.basename(file_path)
                output_path = os.path.join(
                    self.config.UPLOAD_FOLDER,
                    f"enc_{base_name}"
                )
            
            # Ensure output directory exists
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            # Write encrypted data
            with open(output_path, 'wb') as f:
                f.write(encrypted_data)
            
            logger.info(f"✓ File encrypted: {file_path} -> {output_path}")
            
            return {
                'success': True,
                'message': 'File encrypted successfully',
                'encrypted_path': output_path,
                'key': key.decode('utf-8'),
                'salt': base64.b64encode(salt).decode('utf-8'),
                'original_size': file_size,
                'encrypted_size': len(encrypted_data)
            }
            
        except Exception as e:
            logger.error(f"Error encrypting file: {e}")
            return {
                'success': False,
                'message': f'Encryption error: {str(e)}',
                'encrypted_path': None,
                'key': None,
                'salt': None
            }
    
    def decrypt_file(self, encrypted_path, key, output_path=None):
        """
        Decrypt a file using Fernet
        
        Args:
            encrypted_path: Path to encrypted file
            key: Encryption key (base64 encoded string)
            output_path: Optional output path (generated if not provided)
            
        Returns:
            dict with decryption results
        """
        try:
            # Validate encrypted file exists
            if not os.path.exists(encrypted_path):
                return {
                    'success': False,
                    'message': 'Encrypted file not found',
                    'decrypted_path': None,
                    'decrypted_data': None
                }
            
            # Convert key to bytes if string
            if isinstance(key, str):
                key = key.encode('utf-8')
            
            # Create Fernet cipher
            cipher = Fernet(key)
            
            # Read encrypted data
            with open(encrypted_path, 'rb') as f:
                encrypted_data = f.read()
            
            # Decrypt data
            try:
                decrypted_data = cipher.decrypt(encrypted_data)
            except Exception as decrypt_error:
                logger.error(f"Decryption failed: {decrypt_error}")
                return {
                    'success': False,
                    'message': 'Invalid decryption key or corrupted file',
                    'decrypted_path': None,
                    'decrypted_data': None
                }
            
            # If output path provided, write decrypted file
            if output_path:
                # Ensure output directory exists
                os.makedirs(os.path.dirname(output_path), exist_ok=True)
                
                with open(output_path, 'wb') as f:
                    f.write(decrypted_data)
                
                logger.info(f"✓ File decrypted: {encrypted_path} -> {output_path}")
                
                return {
                    'success': True,
                    'message': 'File decrypted successfully',
                    'decrypted_path': output_path,
                    'decrypted_data': None,  # Don't return data if saved to file
                    'decrypted_size': len(decrypted_data)
                }
            else:
                # Return decrypted data without saving
                logger.info(f"✓ File decrypted in memory: {encrypted_path}")
                
                return {
                    'success': True,
                    'message': 'File decrypted successfully',
                    'decrypted_path': None,
                    'decrypted_data': decrypted_data,
                    'decrypted_size': len(decrypted_data)
                }
            
        except Exception as e:
            logger.error(f"Error decrypting file: {e}")
            return {
                'success': False,
                'message': f'Decryption error: {str(e)}',
                'decrypted_path': None,
                'decrypted_data': None
            }
    
    def encrypt_data(self, data, key=None):
        """
        Encrypt raw data (for in-memory operations)
        
        Args:
            data: Data to encrypt (bytes or str)
            key: Optional encryption key (generated if not provided)
            
        Returns:
            dict with encrypted data and key
        """
        try:
            # Convert string to bytes
            if isinstance(data, str):
                data = data.encode('utf-8')
            
            # Generate key if not provided
            if key is None:
                key, salt = self.generate_key()
            elif isinstance(key, str):
                key = key.encode('utf-8')
                salt = None
            else:
                salt = None
            
            # Create cipher
            cipher = Fernet(key)
            
            # Encrypt data
            encrypted_data = cipher.encrypt(data)
            
            return {
                'success': True,
                'encrypted_data': encrypted_data,
                'key': key.decode('utf-8'),
                'salt': base64.b64encode(salt).decode('utf-8') if salt else None
            }
            
        except Exception as e:
            logger.error(f"Error encrypting data: {e}")
            return {
                'success': False,
                'encrypted_data': None,
                'key': None,
                'salt': None
            }
    
    def decrypt_data(self, encrypted_data, key):
        """
        Decrypt raw data (for in-memory operations)
        
        Args:
            encrypted_data: Encrypted data (bytes)
            key: Decryption key
            
        Returns:
            dict with decrypted data
        """
        try:
            # Convert key to bytes if string
            if isinstance(key, str):
                key = key.encode('utf-8')
            
            # Create cipher
            cipher = Fernet(key)
            
            # Decrypt data
            decrypted_data = cipher.decrypt(encrypted_data)
            
            return {
                'success': True,
                'decrypted_data': decrypted_data
            }
            
        except Exception as e:
            logger.error(f"Error decrypting data: {e}")
            return {
                'success': False,
                'decrypted_data': None
            }
    
    def generate_file_hash(self, file_path):
        """
        Generate SHA-256 hash of file for integrity verification
        
        Args:
            file_path: Path to file
            
        Returns:
            str: SHA-256 hash or None
        """
        try:
            sha256_hash = hashlib.sha256()
            
            with open(file_path, 'rb') as f:
                # Read file in chunks to handle large files
                for byte_block in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(byte_block)
            
            return sha256_hash.hexdigest()
            
        except Exception as e:
            logger.error(f"Error generating file hash: {e}")
            return None
    
    def verify_file_integrity(self, file_path, expected_hash):
        """
        Verify file integrity using hash
        
        Args:
            file_path: Path to file
            expected_hash: Expected SHA-256 hash
            
        Returns:
            bool
        """
        actual_hash = self.generate_file_hash(file_path)
        return actual_hash == expected_hash if actual_hash else False
    
    def secure_delete_file(self, file_path):
        """
        Securely delete a file by overwriting before deletion
        
        Args:
            file_path: Path to file to delete
            
        Returns:
            bool: Success status
        """
        try:
            if not os.path.exists(file_path):
                return True
            
            # Get file size
            file_size = os.path.getsize(file_path)
            
            # Overwrite with random data (3 passes)
            with open(file_path, 'wb') as f:
                for _ in range(3):
                    f.seek(0)
                    f.write(os.urandom(file_size))
                    f.flush()
                    os.fsync(f.fileno())
            
            # Delete file
            os.remove(file_path)
            
            logger.info(f"✓ File securely deleted: {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error securely deleting file: {e}")
            return False
    
    def get_file_extension(self, filename):
        """
        Get file extension
        
        Args:
            filename: Filename
            
        Returns:
            str: Extension (without dot)
        """
        return os.path.splitext(filename)[1][1:].lower()
    
    def is_allowed_file(self, filename):
        """
        Check if file type is allowed
        
        Args:
            filename: Filename to check
            
        Returns:
            bool
        """
        extension = self.get_file_extension(filename)
        return extension in self.config.ALLOWED_EXTENSIONS
    
    def generate_secure_filename(self, original_filename):
        """
        Generate secure filename with timestamp and hash
        
        Args:
            original_filename: Original filename
            
        Returns:
            str: Secure filename
        """
        import time
        
        # Get extension
        extension = self.get_file_extension(original_filename)
        
        # Generate timestamp
        timestamp = str(int(time.time() * 1000))
        
        # Generate random hash
        random_hash = hashlib.sha256(os.urandom(32)).hexdigest()[:16]
        
        # Combine
        secure_name = f"{timestamp}_{random_hash}.{extension}"
        
        return secure_name


# Singleton instance
file_encryption = FileEncryption()


def encrypt_file(file_path, output_path=None):
    """Convenience function for file encryption"""
    return file_encryption.encrypt_file(file_path, output_path)


def decrypt_file(encrypted_path, key, output_path=None):
    """Convenience function for file decryption"""
    return file_encryption.decrypt_file(encrypted_path, key, output_path)


def encrypt_data(data, key=None):
    """Convenience function for data encryption"""
    return file_encryption.encrypt_data(data, key)


def decrypt_data(encrypted_data, key):
    """Convenience function for data decryption"""
    return file_encryption.decrypt_data(encrypted_data, key)


def generate_file_hash(file_path):
    """Convenience function for file hash generation"""
    return file_encryption.generate_file_hash(file_path)


def secure_delete_file(file_path):
    """Convenience function for secure file deletion"""
    return file_encryption.secure_delete_file(file_path)


def is_allowed_file(filename):
    """Convenience function to check allowed file types"""
    return file_encryption.is_allowed_file(filename)


def generate_secure_filename(original_filename):
    """Convenience function to generate secure filename"""
    return file_encryption.generate_secure_filename(original_filename)