// Main JavaScript file for the blockchain document transfer application

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
    
    // Handle file upload form
    const uploadForm = document.getElementById('upload-form');
    if (uploadForm) {
        uploadForm.addEventListener('submit', handleUpload);
    }
    
    // File input change handler - show selected filename
    const fileInput = document.getElementById('document-file');
    if (fileInput) {
        fileInput.addEventListener('change', function() {
            const fileNameDisplay = document.getElementById('file-name-display');
            if (fileNameDisplay) {
                fileNameDisplay.textContent = this.files.length > 0 ? this.files[0].name : 'No file selected';
            }
            
            // Enable/disable submit button based on file selection
            const submitBtn = document.querySelector('#upload-form button[type="submit"]');
            if (submitBtn) {
                submitBtn.disabled = this.files.length === 0;
            }
        });
    }
    
    // Display blockchain status if on dashboard
    const blockchainStatus = document.getElementById('blockchain-status');
    if (blockchainStatus) {
        updateBlockchainStatus();
        // Update every 30 seconds
        setInterval(updateBlockchainStatus, 30000);
    }
});

// Handle document upload with client-side encryption
async function handleUpload(event) {
    event.preventDefault();
    
    const fileInput = document.getElementById('document-file');
    const file = fileInput.files[0];
    
    if (!file) {
        showAlert('Please select a file to upload', 'danger');
        return;
    }
    
    // Show loading state
    const submitBtn = document.querySelector('#upload-form button[type="submit"]');
    const originalBtnText = submitBtn.innerHTML;
    submitBtn.disabled = true;
    submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> Encrypting...';
    
    try {
        // Encrypt the file client-side
        const encryptedFile = await handleFileUpload(fileInput);
        
        // Create FormData object for the upload
        const formData = new FormData();
        formData.append('document', new Blob([encryptedFile.encryptedData]), encryptedFile.fileName);
        formData.append('document_key', arrayBufferToBase64(encryptedFile.encryptionKey));
        
        // Update button text
        submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> Uploading...';
        
        // Send the encrypted file to the server
        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });
        
        if (response.ok) {
            // Redirect to dashboard or show success message
            window.location.href = '/dashboard';
        } else {
            const errorData = await response.json();
            showAlert(`Upload failed: ${errorData.message || 'Unknown error'}`, 'danger');
            submitBtn.disabled = false;
            submitBtn.innerHTML = originalBtnText;
        }
    } catch (error) {
        console.error('Error during upload:', error);
        showAlert(`Upload failed: ${error.message || 'Unknown error'}`, 'danger');
        submitBtn.disabled = false;
        submitBtn.innerHTML = originalBtnText;
    }
}

// Fetch blockchain status
async function updateBlockchainStatus() {
    try {
        const response = await fetch('/api/chain');
        if (response.ok) {
            const data = await response.json();
            const statusElement = document.getElementById('blockchain-status');
            if (statusElement) {
                const lastBlock = data[data.length - 1];
                statusElement.innerHTML = `
                    <div class="card-body">
                        <h5 class="card-title">Blockchain Status</h5>
                        <p><strong>Chain Length:</strong> ${data.length} blocks</p>
                        <p><strong>Latest Block:</strong> #${lastBlock.index}</p>
                        <p><strong>Block Hash:</strong> <span class="text-monospace">${lastBlock.hash.substring(0, 16)}...</span></p>
                        <p><strong>Transactions:</strong> ${lastBlock.transactions.length}</p>
                        <p><strong>Timestamp:</strong> ${new Date(lastBlock.timestamp * 1000).toLocaleString()}</p>
                    </div>
                `;
            }
        }
    } catch (error) {
        console.error('Error fetching blockchain status:', error);
    }
}

// Show alert message
function showAlert(message, type = 'info') {
    const alertsContainer = document.getElementById('alerts-container');
    if (!alertsContainer) return;
    
    const alertElement = document.createElement('div');
    alertElement.className = `alert alert-${type} alert-dismissible fade show`;
    alertElement.role = 'alert';
    
    alertElement.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
    `;
    
    alertsContainer.appendChild(alertElement);
    
    // Auto-dismiss after 5 seconds
    setTimeout(() => {
        alertElement.classList.remove('show');
        setTimeout(() => alertElement.remove(), 300);
    }, 5000);
}

// Download and decrypt document
async function downloadDocument(documentId, filename) {
    try {
        // Show loading state
        const downloadBtn = document.querySelector(`button[data-document-id="${documentId}"]`);
        if (downloadBtn) {
            const originalBtnText = downloadBtn.innerHTML;
            downloadBtn.disabled = true;
            downloadBtn.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> Downloading...';
            
            // Fetch the encrypted document
            const response = await fetch(`/document/download/${documentId}`);
            
            if (response.ok) {
                // Get the document as blob
                const blob = await response.blob();
                
                // Create a download link and trigger it
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.style.display = 'none';
                a.href = url;
                a.download = filename;
                document.body.appendChild(a);
                a.click();
                window.URL.revokeObjectURL(url);
                
                showAlert(`Document "${filename}" downloaded successfully`, 'success');
            } else {
                const errorData = await response.json();
                showAlert(`Download failed: ${errorData.message || 'Unknown error'}`, 'danger');
            }
            
            // Restore button state
            downloadBtn.disabled = false;
            downloadBtn.innerHTML = originalBtnText;
        }
    } catch (error) {
        console.error('Error downloading document:', error);
        showAlert(`Download failed: ${error.message || 'Unknown error'}`, 'danger');
        
        // Restore button state if needed
        const downloadBtn = document.querySelector(`button[data-document-id="${documentId}"]`);
        if (downloadBtn) {
            downloadBtn.disabled = false;
            downloadBtn.innerHTML = 'Download';
        }
    }
}

// Mine a new block (manual mining for demonstration)
async function mineNewBlock() {
    try {
        const mineBtn = document.getElementById('mine-button');
        if (mineBtn) {
            const originalBtnText = mineBtn.innerHTML;
            mineBtn.disabled = true;
            mineBtn.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> Mining...';
            
            const response = await fetch('/api/mine');
            
            if (response.ok) {
                const data = await response.json();
                showAlert(`New block mined successfully: Block #${data.index}`, 'success');
                updateBlockchainStatus();
            } else {
                const errorData = await response.json();
                showAlert(`Mining failed: ${errorData.message || 'Unknown error'}`, 'danger');
            }
            
            mineBtn.disabled = false;
            mineBtn.innerHTML = originalBtnText;
        }
    } catch (error) {
        console.error('Error mining block:', error);
        showAlert(`Mining failed: ${error.message || 'Unknown error'}`, 'danger');
        
        const mineBtn = document.getElementById('mine-button');
        if (mineBtn) {
            mineBtn.disabled = false;
            mineBtn.innerHTML = 'Mine New Block';
        }
    }
}
