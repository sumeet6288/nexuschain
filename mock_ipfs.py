import hashlib
import os
import json
import logging
from datetime import datetime

# Configure logging
logger = logging.getLogger(__name__)

class IPFSMock:
    """
    A mock implementation of IPFS for storing and retrieving files.
    In a real implementation, this would connect to an actual IPFS node.
    """
    
    def __init__(self, storage_dir='./ipfs_storage'):
        """
        Initialize the IPFS mock with a local storage directory.
        """
        self.storage_dir = storage_dir
        
        # Create storage directory if it doesn't exist
        if not os.path.exists(storage_dir):
            os.makedirs(storage_dir)
            logger.info(f"Created IPFS storage directory: {storage_dir}")
        
        self.files = {}  # In-memory storage for files (hash -> data)
        self._load_existing_files()
    
    def _load_existing_files(self):
        """
        Load existing files from the storage directory into memory.
        """
        try:
            for filename in os.listdir(self.storage_dir):
                file_path = os.path.join(self.storage_dir, filename)
                if os.path.isfile(file_path):
                    with open(file_path, 'rb') as f:
                        file_data = f.read()
                        self.files[filename] = file_data
            
            logger.info(f"Loaded {len(self.files)} existing files from IPFS storage")
        except Exception as e:
            logger.error(f"Error loading existing files: {e}")
    
    def add(self, data):
        """
        Add a file to the IPFS mock storage.
        Returns the IPFS hash (CID) of the file.
        """
        # Generate a hash for the data (simulating IPFS CID)
        ipfs_hash = hashlib.sha256(data).hexdigest()
        
        # Store the data in memory
        self.files[ipfs_hash] = data
        
        # Also save to disk for persistence
        try:
            file_path = os.path.join(self.storage_dir, ipfs_hash)
            with open(file_path, 'wb') as f:
                f.write(data)
            
            # Record metadata about the file
            metadata = {
                'hash': ipfs_hash,
                'size': len(data),
                'timestamp': datetime.utcnow().isoformat()
            }
            
            metadata_path = os.path.join(self.storage_dir, f"{ipfs_hash}_meta.json")
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f)
            
            logger.debug(f"Added file to IPFS mock: {ipfs_hash} (size: {len(data)} bytes)")
        except Exception as e:
            logger.error(f"Error storing file {ipfs_hash}: {e}")
        
        return ipfs_hash
    
    def get(self, ipfs_hash):
        """
        Retrieve a file from IPFS mock storage by its hash.
        Returns the file data or None if not found.
        """
        # First check in-memory cache
        if ipfs_hash in self.files:
            logger.debug(f"Retrieved file from IPFS mock (memory): {ipfs_hash}")
            return self.files[ipfs_hash]
        
        # If not in memory, try to load from disk
        try:
            file_path = os.path.join(self.storage_dir, ipfs_hash)
            if os.path.exists(file_path):
                with open(file_path, 'rb') as f:
                    data = f.read()
                
                # Add to in-memory cache
                self.files[ipfs_hash] = data
                
                logger.debug(f"Retrieved file from IPFS mock (disk): {ipfs_hash}")
                return data
        except Exception as e:
            logger.error(f"Error retrieving file {ipfs_hash}: {e}")
        
        logger.warning(f"File not found in IPFS mock: {ipfs_hash}")
        return None
    
    def pin(self, ipfs_hash):
        """
        Pin a file to keep it in the IPFS network (mock operation).
        In a real IPFS implementation, this would prevent garbage collection.
        """
        if ipfs_hash in self.files or os.path.exists(os.path.join(self.storage_dir, ipfs_hash)):
            pin_file = os.path.join(self.storage_dir, f"{ipfs_hash}_pinned")
            with open(pin_file, 'w') as f:
                f.write(str(datetime.utcnow().isoformat()))
            
            logger.debug(f"Pinned file in IPFS mock: {ipfs_hash}")
            return True
        
        logger.warning(f"Cannot pin file - not found: {ipfs_hash}")
        return False
    
    def is_pinned(self, ipfs_hash):
        """
        Check if a file is pinned in the IPFS network (mock operation).
        """
        pin_file = os.path.join(self.storage_dir, f"{ipfs_hash}_pinned")
        return os.path.exists(pin_file)
    
    def unpin(self, ipfs_hash):
        """
        Unpin a file from the IPFS network (mock operation).
        """
        pin_file = os.path.join(self.storage_dir, f"{ipfs_hash}_pinned")
        if os.path.exists(pin_file):
            os.remove(pin_file)
            logger.debug(f"Unpinned file from IPFS mock: {ipfs_hash}")
            return True
        
        logger.warning(f"Cannot unpin file - not pinned: {ipfs_hash}")
        return False
    
    def list_files(self):
        """
        List all files in the IPFS mock storage.
        """
        files_list = []
        for hash_value, data in self.files.items():
            metadata_path = os.path.join(self.storage_dir, f"{hash_value}_meta.json")
            metadata = {}
            
            if os.path.exists(metadata_path):
                try:
                    with open(metadata_path, 'r') as f:
                        metadata = json.load(f)
                except:
                    pass
            
            files_list.append({
                'hash': hash_value,
                'size': len(data),
                'pinned': self.is_pinned(hash_value),
                **metadata
            })
        
        return files_list
