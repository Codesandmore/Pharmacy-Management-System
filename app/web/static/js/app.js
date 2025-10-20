// Custom JavaScript for Pharmacy PMS

// Initialize HTMX
document.addEventListener('DOMContentLoaded', function() {
    // Configure HTMX
    htmx.config.requestClass = 'htmx-request';
    htmx.config.indicatorClass = 'htmx-indicator';
    
    // Add loading indicators
    document.body.addEventListener('htmx:beforeRequest', function(evt) {
        // Add spinner to buttons
        const button = evt.detail.elt;
        if (button.tagName === 'BUTTON') {
            const originalText = button.innerHTML;
            button.dataset.originalText = originalText;
            button.innerHTML = '<span class="spinner"></span>' + originalText;
            button.disabled = true;
        }
    });
    
    document.body.addEventListener('htmx:afterRequest', function(evt) {
        // Remove spinner from buttons
        const button = evt.detail.elt;
        if (button.tagName === 'BUTTON' && button.dataset.originalText) {
            button.innerHTML = button.dataset.originalText;
            button.disabled = false;
            delete button.dataset.originalText;
        }
    });
    
    // Handle form validation
    document.body.addEventListener('htmx:responseError', function(evt) {
        showAlert('Request failed. Please try again.', 'error');
    });
});

// Utility functions
function showAlert(message, type = 'info') {
    const alertsContainer = document.querySelector('main .container');
    const alert = document.createElement('article');
    alert.className = `alert alert-${type}`;
    alert.innerHTML = `
        ${message}
        <a href="#close" aria-label="Close" class="close" onclick="this.parentElement.remove()">×</a>
    `;
    
    // Insert after navigation but before existing content
    const firstChild = alertsContainer.firstElementChild;
    alertsContainer.insertBefore(alert, firstChild);
    
    // Auto-remove after 5 seconds
    setTimeout(() => {
        if (alert.parentElement) {
            alert.remove();
        }
    }, 5000);
}

// Location code formatting
function formatLocationCode(input) {
    // Remove any non-alphanumeric characters
    let value = input.value.replace(/[^A-Za-z0-9]/g, '');
    
    // Add dashes in the right places for C##-D##-B## format
    if (value.length > 3) {
        value = value.substring(0, 3) + '-' + value.substring(3);
    }
    if (value.length > 7) {
        value = value.substring(0, 7) + '-' + value.substring(7);
    }
    
    // Limit to proper length
    if (value.length > 11) {
        value = value.substring(0, 11);
    }
    
    input.value = value.toUpperCase();
}

// Initialize location code inputs
document.addEventListener('DOMContentLoaded', function() {
    const locationInputs = document.querySelectorAll('input[data-location-code]');
    locationInputs.forEach(input => {
        input.addEventListener('input', function() {
            formatLocationCode(this);
        });
    });
});

// Copy to clipboard functionality
function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(function() {
        showAlert('Copied to clipboard!', 'success');
    }).catch(function() {
        showAlert('Failed to copy to clipboard', 'error');
    });
}

// Confirm dialogs
function confirmAction(message, callback) {
    if (confirm(message)) {
        callback();
    }
}

// Auto-refresh functionality
let autoRefreshInterval;

function startAutoRefresh(url, targetId, intervalMs = 30000) {
    stopAutoRefresh();
    autoRefreshInterval = setInterval(() => {
        htmx.ajax('GET', url, {target: '#' + targetId});
    }, intervalMs);
}

function stopAutoRefresh() {
    if (autoRefreshInterval) {
        clearInterval(autoRefreshInterval);
        autoRefreshInterval = null;
    }
}

// Stock level color coding
function getStockLevelClass(qtyOnHand, qtyReserved) {
    const available = qtyOnHand - qtyReserved;
    if (available <= 0) return 'text-danger';
    if (available <= 10) return 'text-warning';
    return 'text-success';
}

// Expiry date color coding
function getExpiryClass(expiryDate) {
    const today = new Date();
    const expiry = new Date(expiryDate);
    const daysUntilExpiry = Math.ceil((expiry - today) / (1000 * 60 * 60 * 24));
    
    if (daysUntilExpiry < 0) return 'text-danger'; // Expired
    if (daysUntilExpiry <= 30) return 'text-warning'; // Expiring soon
    if (daysUntilExpiry <= 90) return 'text-info'; // Monitor
    return 'text-success'; // Good
}

// Initialize tooltips and other UI enhancements
document.addEventListener('DOMContentLoaded', function() {
    // Add click handlers for copyable elements
    document.querySelectorAll('[data-copyable]').forEach(element => {
        element.style.cursor = 'pointer';
        element.title = 'Click to copy';
        element.addEventListener('click', function() {
            copyToClipboard(this.textContent);
        });
    });
    
    // Add auto-complete for item codes
    const itemCodeInputs = document.querySelectorAll('input[data-item-code]');
    itemCodeInputs.forEach(input => {
        input.addEventListener('input', debounce(function() {
            if (this.value.length >= 2) {
                // Could add autocomplete functionality here
            }
        }, 300));
    });
});

// Debounce utility
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}