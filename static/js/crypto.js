/**
 * Crypto utilities for client-side encryption/decryption
 */

// Generate a random AES-256 key
async function generateDocumentKey() {
    const key = await window.crypto.subtle.generateKey(
        {
            name: "AES-GCM",
            length: 256,
        },
        true,
        ["encrypt", "decrypt"]
    );
    
    return key;
}

// Export key to ArrayBuffer
async function exportKey(key) {
    const exportedKey = await window.crypto.subtle.exportKey("raw", key);
    return exportedKey;
}

// Import key from ArrayBuffer
async function importKey(keyData) {
    const key = await window.crypto.subtle.importKey(
        "raw",
        keyData,
        {
            name: "AES-GCM",
            length: 256,
        },
        true,
        ["encrypt", "decrypt"]
    );
    
    return key;
}

// Convert ArrayBuffer to Base64 string
function arrayBufferToBase64(buffer) {
    let binary = '';
    const bytes = new Uint8Array(buffer);
    for (let i = 0; i < bytes.byteLength; i++) {
        binary += String.fromCharCode(bytes[i]);
    }
    return window.btoa(binary);
}

// Convert Base64 string to ArrayBuffer
function base64ToArrayBuffer(base64) {
    const binaryString = window.atob(base64);
    const len = binaryString.length;
    const bytes = new Uint8Array(len);
    for (let i = 0; i < len; i++) {
        bytes[i] = binaryString.charCodeAt(i);
    }
    return bytes.buffer;
}

// Encrypt file data with AES key
async function encryptFile(fileData, key) {
    // Generate a random IV
    const iv = window.crypto.getRandomValues(new Uint8Array(12));
    
    // Encrypt the file data
    const encryptedData = await window.crypto.subtle.encrypt(
        {
            name: "AES-GCM",
            iv: iv
        },
        key,
        fileData
    );
    
    // Combine IV and encrypted data
    const encryptedFile = new Uint8Array(iv.length + encryptedData.byteLength);
    encryptedFile.set(iv, 0);
    encryptedFile.set(new Uint8Array(encryptedData), iv.length);
    
    return encryptedFile.buffer;
}

// Decrypt file data with AES key
async function decryptFile(encryptedData, key) {
    // Extract IV from the beginning of the encrypted data
    const iv = encryptedData.slice(0, 12);
    const data = encryptedData.slice(12);
    
    // Decrypt the file data
    const decryptedData = await window.crypto.subtle.decrypt(
        {
            name: "AES-GCM",
            iv: new Uint8Array(iv)
        },
        key,
        data
    );
    
    return decryptedData;
}

// Handle file upload and client-side encryption
async function handleFileUpload(fileInput) {
    // Get the file from the input element
    const file = fileInput.files[0];
    if (!file) {
        console.error('No file selected');
        return;
    }
    
    try {
        // Read the file
        const fileData = await readFileAsArrayBuffer(file);
        
        // Generate an encryption key
        const key = await generateDocumentKey();
        
        // Encrypt the file
        const encryptedData = await encryptFile(fileData, key);
        
        // Export the key for sending to the server
        const exportedKey = await exportKey(key);
        
        // Return the encrypted data and the key
        return {
            fileName: file.name,
            encryptedData: encryptedData,
            encryptionKey: exportedKey
        };
    } catch (error) {
        console.error('Error encrypting file:', error);
        throw error;
    }
}

// Read a file as an ArrayBuffer
function readFileAsArrayBuffer(file) {
    return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result);
        reader.onerror = () => reject(reader.error);
        reader.readAsArrayBuffer(file);
    });
}

// Create a hash of a file using SHA-256
async function hashFile(fileData) {
    const hashBuffer = await window.crypto.subtle.digest('SHA-256', fileData);
    const hashArray = Array.from(new Uint8Array(hashBuffer));
    const hashHex = hashArray.map(b => b.toString(16).padStart(2, '0')).join('');
    return hashHex;
}
