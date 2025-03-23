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
                        <h5 class="card-title text-glow"><i class="fas fa-link me-2"></i>Blockchain Network Status</h5>
                        <div class="blockchain-info">
                            <div class="row g-3">
                                <div class="col-md-4 text-center">
                                    <div class="p-2">
                                        <div><i class="fas fa-cubes mb-2" style="color: var(--neon-blue); filter: drop-shadow(0 0 5px var(--neon-blue));"></i></div>
                                        <div class="text-monospace" style="font-size: 0.8rem; opacity: 0.7;">ACTIVE NODES</div>
                                        <h4 class="text-glow">1</h4>
                                    </div>
                                </div>
                                <div class="col-md-4 text-center">
                                    <div class="p-2">
                                        <div><i class="fas fa-microchip mb-2" style="color: var(--neon-purple); filter: drop-shadow(0 0 5px var(--neon-purple));"></i></div>
                                        <div class="text-monospace" style="font-size: 0.8rem; opacity: 0.7;">TRANSACTIONS</div>
                                        <h4 class="text-glow">${countTotalTransactions(data)}</h4>
                                    </div>
                                </div>
                                <div class="col-md-4 text-center">
                                    <div class="p-2">
                                        <div><i class="fas fa-shield-alt mb-2" style="color: var(--neon-pink); filter: drop-shadow(0 0 5px var(--neon-pink));"></i></div>
                                        <div class="text-monospace" style="font-size: 0.8rem; opacity: 0.7;">SECURITY LEVEL</div>
                                        <h4 class="text-glow">SHA-256</h4>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                `;
            }
            
            // Update blockchain visualization
            renderBlockchainVisualization(data);
        }
    } catch (error) {
        console.error('Error fetching blockchain status:', error);
    }
}

// Count total transactions in the blockchain
function countTotalTransactions(chain) {
    return chain.reduce((total, block) => total + (block.transactions ? block.transactions.length : 0), 0);
}

// Render the blockchain visualization
function renderBlockchainVisualization(chain) {
    const blocksContainer = document.getElementById('blockchain-blocks');
    const connectionsContainer = document.getElementById('blockchain-connections');
    
    if (!blocksContainer || !connectionsContainer) return;
    
    // Clear previous content
    blocksContainer.innerHTML = '';
    connectionsContainer.innerHTML = '';
    
    // Create blocks with staggered animation delay
    chain.forEach((block, index) => {
        const blockElement = document.createElement('div');
        blockElement.className = 'blockchain-block';
        blockElement.id = `block-${index}`;
        blockElement.style.cssText = `
            min-width: 180px;
            margin-right: 40px;
            padding: 1rem;
            background: rgba(10, 36, 99, 0.3);
            border: 1px solid rgba(0, 243, 255, 0.3);
            border-radius: 8px;
            position: relative;
            box-shadow: 0 0 15px rgba(0, 243, 255, 0.1);
            animation: fadeIn 0.6s ${index * 0.1}s both;
            transform-origin: center left;
        `;
        
        // Hover effect for blocks
        blockElement.onmouseenter = function() {
            this.style.boxShadow = '0 0 20px rgba(0, 243, 255, 0.3)';
            this.style.borderColor = 'rgba(0, 243, 255, 0.6)';
        };
        
        blockElement.onmouseleave = function() {
            this.style.boxShadow = '0 0 15px rgba(0, 243, 255, 0.1)';
            this.style.borderColor = 'rgba(0, 243, 255, 0.3)';
        };
        
        // Block content
        const blockContent = `
            <div class="d-flex justify-content-between align-items-center mb-2">
                <span class="cyber-badge">Block #${block.index}</span>
                <span class="text-monospace" style="font-size: 0.75rem; color: rgba(0, 243, 255, 0.7);">${formatTimestamp(block.timestamp)}</span>
            </div>
            <div style="font-size: 0.7rem; margin-bottom: 0.5rem; color: rgba(255,255,255,0.6);">Previous Hash:</div>
            <div class="text-monospace mb-2" style="font-size: 0.65rem; color: var(--neon-blue); word-break: break-all; opacity: 0.8;">${block.previous_hash || '0'.repeat(64)}</div>
            <div class="d-flex justify-content-between align-items-center">
                <span style="font-size: 0.7rem; color: rgba(255,255,255,0.6);">Transactions:</span>
                <span class="cyber-badge">${block.transactions ? block.transactions.length : 0}</span>
            </div>
        `;
        
        blockElement.innerHTML = blockContent;
        blocksContainer.appendChild(blockElement);
        
        // Draw connections between blocks
        if (index > 0) {
            setTimeout(() => {
                drawConnection(index - 1, index);
            }, (index + 1) * 100); // Stagger connections too
        }
    });
    
    // Add keyframe animation for fade-in effect
    if (!document.getElementById('blockchain-animations')) {
        const style = document.createElement('style');
        style.id = 'blockchain-animations';
        style.textContent = `
            @keyframes fadeIn {
                from { opacity: 0; transform: translateY(10px); }
                to { opacity: 1; transform: translateY(0); }
            }
            
            @keyframes drawLine {
                from { stroke-dashoffset: 100; }
                to { stroke-dashoffset: 0; }
            }
        `;
        document.head.appendChild(style);
    }
}

// Draw an SVG connection between two blocks
function drawConnection(fromIndex, toIndex) {
    const connectionsContainer = document.getElementById('blockchain-connections');
    if (!connectionsContainer) return;
    
    const fromBlock = document.getElementById(`block-${fromIndex}`);
    const toBlock = document.getElementById(`block-${toIndex}`);
    
    if (!fromBlock || !toBlock) return;
    
    const fromRect = fromBlock.getBoundingClientRect();
    const toRect = toBlock.getBoundingClientRect();
    const containerRect = connectionsContainer.getBoundingClientRect();
    
    // Calculate positions relative to the container
    const startX = (fromRect.right - containerRect.left);
    const startY = (fromRect.top + fromRect.height/2 - containerRect.top);
    const endX = (toRect.left - containerRect.left);
    const endY = (toRect.top + toRect.height/2 - containerRect.top);
    
    // Create SVG line
    const svgNS = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(svgNS, "svg");
    svg.setAttribute("width", "100%");
    svg.setAttribute("height", "100%");
    svg.style.position = "absolute";
    svg.style.top = "0";
    svg.style.left = "0";
    svg.style.pointerEvents = "none";
    
    // Create the connection line
    const line = document.createElementNS(svgNS, "path");
    const curveOffset = (endX - startX) / 2;
    
    // Path with curve
    const path = `M ${startX} ${startY} C ${startX + curveOffset/3} ${startY}, ${endX - curveOffset/3} ${endY}, ${endX} ${endY}`;
    
    line.setAttribute("d", path);
    line.setAttribute("stroke", "var(--neon-blue)");
    line.setAttribute("stroke-width", "2");
    line.setAttribute("fill", "none");
    line.setAttribute("stroke-dasharray", "5,3");
    line.setAttribute("stroke-linecap", "round");
    line.setAttribute("filter", "drop-shadow(0 0 2px var(--neon-blue))");
    
    // Animation
    line.style.strokeDasharray = "100";
    line.style.strokeDashoffset = "100";
    line.style.animation = "drawLine 0.6s forwards";
    
    svg.appendChild(line);
    connectionsContainer.appendChild(svg);
}

// Format timestamp for display
function formatTimestamp(timestamp) {
    if (!timestamp) return 'Genesis';
    
    const date = new Date(timestamp * 1000);
    return date.toLocaleDateString() + ' ' + date.toLocaleTimeString();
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
