// Delivery Environment Dashboard JavaScript

// Global variables
let currentCaseId = null;
let evaluationData = [];

// Initialize dashboard
document.addEventListener('DOMContentLoaded', function() {
    initializeDashboard();
});

function initializeDashboard() {
    // Load initial data
    loadAgentStatus();
    loadDatasetStats();
    loadCases();
    loadEvaluationResults();
    
    // Set up event listeners
    setupEventListeners();
    
    // Auto-refresh agent status
    setInterval(loadAgentStatus, 30000); // Every 30 seconds
}

function setupEventListeners() {
    // Agent configuration form
    document.getElementById('agent-config-form').addEventListener('submit', function(e) {
        e.preventDefault();
        configureAgent();
    });
    
    // Temperature slider
    document.getElementById('temperature').addEventListener('input', function(e) {
        document.getElementById('temp-value').textContent = e.target.value;
    });
    
    // Case filtering
    document.getElementById('difficulty-filter').addEventListener('change', loadCases);
    document.getElementById('search-input').addEventListener('input', debounce(loadCases, 500));
    
    // Evaluation buttons
    document.getElementById('evaluate-single-btn').addEventListener('click', evaluateSingleCase);
    document.getElementById('evaluate-batch-btn').addEventListener('click', evaluateBatchCases);
    
    // Export results
    document.getElementById('export-results-btn').addEventListener('click', exportResults);
    
    // Modal evaluation button
    document.getElementById('evaluate-from-modal').addEventListener('click', function() {
        const modal = bootstrap.Modal.getInstance(document.getElementById('caseModal'));
        modal.hide();
        document.getElementById('single-case-id').value = currentCaseId;
        // Switch to evaluate tab
        document.getElementById('evaluate-tab').click();
        evaluateSingleCase();
    });
}

// API Functions
async function loadAgentStatus() {
    try {
        const response = await fetch('/api/agent/status');
        const data = await response.json();
        
        updateAgentStatus(data);
    } catch (error) {
        console.error('Error loading agent status:', error);
        updateAgentStatus({ configured: false, message: 'Error loading status' });
    }
}

async function configureAgent() {
    const formData = {
        model_name: document.getElementById('model-name').value,
        temperature: parseFloat(document.getElementById('temperature').value),
        api_key: document.getElementById('api-key').value
    };
    
    try {
        const response = await fetch('/api/agent/configure', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(formData)
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showAlert('Agent configured successfully!', 'success');
            loadAgentStatus();
        } else {
            showAlert('Error configuring agent: ' + data.error, 'danger');
        }
    } catch (error) {
        console.error('Error configuring agent:', error);
        showAlert('Error configuring agent', 'danger');
    }
}

async function loadDatasetStats() {
    try {
        const response = await fetch('/api/stats');
        const data = await response.json();
        
        document.getElementById('total-cases').textContent = data.total_cases;
        document.getElementById('easy-cases').textContent = data.easy_cases;
        document.getElementById('medium-cases').textContent = data.medium_cases;
        document.getElementById('hard-cases').textContent = data.hard_cases;
    } catch (error) {
        console.error('Error loading dataset stats:', error);
    }
}

async function loadCases() {
    const difficulty = document.getElementById('difficulty-filter').value;
    const search = document.getElementById('search-input').value;
    
    let url = '/api/cases?';
    if (difficulty !== 'all') url += `difficulty=${difficulty}&`;
    if (search) url += `search=${encodeURIComponent(search)}`;
    
    try {
        const response = await fetch(url);
        const data = await response.json();
        
        populateCasesTable(data.cases);
    } catch (error) {
        console.error('Error loading cases:', error);
        document.getElementById('cases-table').innerHTML = 
            '<tr><td colspan="7" class="text-center text-danger">Error loading cases</td></tr>';
    }
}

function populateCasesTable(cases) {
    const tbody = document.getElementById('cases-table');
    
    if (cases.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" class="text-center text-muted">No cases found</td></tr>';
        return;
    }
    
    tbody.innerHTML = cases.map(case_ => `
        <tr>
            <td><code>${case_.case_id}</code></td>
            <td><span class="badge badge-${case_.difficulty}">${case_.difficulty.toUpperCase()}</span></td>
            <td>₹${case_.order_value.toFixed(2)}</td>
            <td>
                <div class="d-flex align-items-center">
                    <span>${case_.trust_score.toFixed(2)}</span>
                    ${getTrustIndicator(case_.trust_score)}
                </div>
            </td>
            <td>${case_.refund_count}</td>
            <td>${case_.complaint_delay} days</td>
            <td>
                <button class="btn btn-sm btn-outline-primary btn-action" onclick="showCaseDetails('${case_.case_id}')">
                    <i class="fas fa-eye"></i> View
                </button>
                <button class="btn btn-sm btn-outline-success btn-action" onclick="quickEvaluate('${case_.case_id}')">
                    <i class="fas fa-play"></i> Test
                </button>
            </td>
        </tr>
    `).join('');
}

function getTrustIndicator(trustScore) {
    if (trustScore >= 0.8) {
        return '<i class="fas fa-circle text-success" style="font-size: 0.5rem;"></i>';
    } else if (trustScore >= 0.5) {
        return '<i class="fas fa-circle text-warning" style="font-size: 0.5rem;"></i>';
    } else {
        return '<i class="fas fa-circle text-danger" style="font-size: 0.5rem;"></i>';
    }
}

async function showCaseDetails(caseId) {
    currentCaseId = caseId;
    
    try {
        const response = await fetch(`/api/case/${caseId}`);
        const case_ = await response.json();
        
        if (response.ok) {
            populateCaseModal(case_);
            const modal = new bootstrap.Modal(document.getElementById('caseModal'));
            modal.show();
        } else {
            showAlert('Error loading case details', 'danger');
        }
    } catch (error) {
        console.error('Error loading case details:', error);
        showAlert('Error loading case details', 'danger');
    }
}

function populateCaseModal(case_) {
    const modalBody = document.getElementById('case-details');
    
    modalBody.innerHTML = `
        <div class="row">
            <div class="col-md-6">
                <h6>Basic Information</h6>
                <div class="case-detail-row">
                    <span class="case-detail-label">Case ID:</span>
                    <span class="case-detail-value"><code>${case_.case_id}</code></span>
                </div>
                <div class="case-detail-row">
                    <span class="case-detail-label">Difficulty:</span>
                    <span class="case-detail-value"><span class="badge badge-${case_.difficulty}">${case_.difficulty.toUpperCase()}</span></span>
                </div>
                <div class="case-detail-row">
                    <span class="case-detail-label">Order Value:</span>
                    <span class="case-detail-value">₹${case_.order_value.toFixed(2)}</span>
                </div>
                <div class="case-detail-row">
                    <span class="case-detail-label">Item Type:</span>
                    <span class="case-detail-value">${case_.item_type}</span>
                </div>
                <div class="case-detail-row">
                    <span class="case-detail-label">Location:</span>
                    <span class="case-detail-value">${case_.location_type}</span>
                </div>
            </div>
            <div class="col-md-6">
                <h6>Customer Information</h6>
                <div class="case-detail-row">
                    <span class="case-detail-label">Trust Score:</span>
                    <span class="case-detail-value">${case_.trust_score.toFixed(2)} ${getTrustIndicator(case_.trust_score)}</span>
                </div>
                <div class="case-detail-row">
                    <span class="case-detail-label">Refund Count:</span>
                    <span class="case-detail-value">${case_.refund_count}</span>
                </div>
                <div class="case-detail-row">
                    <span class="case-detail-label">Customer Age:</span>
                    <span class="case-detail-value">${case_.customer_age_months} months</span>
                </div>
                <div class="case-detail-row">
                    <span class="case-detail-label">Previous Complaints:</span>
                    <span class="case-detail-value">${case_.previous_complaints}</span>
                </div>
                <div class="case-detail-row">
                    <span class="case-detail-label">Complaint Delay:</span>
                    <span class="case-detail-value">${case_.complaint_delay} days</span>
                </div>
            </div>
        </div>
        
        <div class="row mt-3">
            <div class="col-md-6">
                <h6>Delivery Verification</h6>
                <div class="case-detail-row">
                    <span class="case-detail-label">OTP Verified:</span>
                    <span class="case-detail-value">${case_.otp_verified ? '<i class="fas fa-check text-success"></i> Yes' : '<i class="fas fa-times text-danger"></i> No'}</span>
                </div>
                <div class="case-detail-row">
                    <span class="case-detail-label">Delivery Photo:</span>
                    <span class="case-detail-value">${case_.delivery_photo ? '<i class="fas fa-check text-success"></i> Yes' : '<i class="fas fa-times text-danger"></i> No'}</span>
                </div>
                <div class="case-detail-row">
                    <span class="case-detail-label">GPS Confirmed:</span>
                    <span class="case-detail-value">${case_.gps_confirmed ? '<i class="fas fa-check text-success"></i> Yes' : '<i class="fas fa-times text-danger"></i> No'}</span>
                </div>
                <div class="case-detail-row">
                    <span class="case-detail-label">Partner Rating:</span>
                    <span class="case-detail-value">${case_.delivery_partner_rating}/5.0</span>
                </div>
            </div>
            <div class="col-md-6">
                <h6>Complaint Details</h6>
                <div class="case-detail-row">
                    <span class="case-detail-label">Description:</span>
                    <span class="case-detail-value">${case_.complaint_description}</span>
                </div>
                <div class="case-detail-row">
                    <span class="case-detail-label">Correct Action:</span>
                    <span class="case-detail-value"><span class="badge bg-primary">${case_.correct_action}</span></span>
                </div>
            </div>
        </div>
    `;
}

async function quickEvaluate(caseId) {
    document.getElementById('single-case-id').value = caseId;
    // Switch to evaluate tab
    document.getElementById('evaluate-tab').click();
    evaluateSingleCase();
}

async function evaluateSingleCase() {
    const caseId = document.getElementById('single-case-id').value.trim();
    
    if (!caseId) {
        showAlert('Please enter a case ID', 'warning');
        return;
    }
    
    // Show loading state
    const resultsDiv = document.getElementById('evaluation-results');
    const resultsContent = document.getElementById('results-content');
    resultsDiv.style.display = 'block';
    resultsContent.innerHTML = '<div class="text-center"><div class="spinner-border" role="status"></div><p class="mt-2">Evaluating case...</p></div>';
    
    try {
        const response = await fetch('/api/evaluate', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ case_id: caseId })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            displaySingleResult(data);
            loadEvaluationResults(); // Refresh results history
        } else {
            resultsContent.innerHTML = `<div class="alert alert-danger">Error: ${data.error}</div>`;
        }
    } catch (error) {
        console.error('Error evaluating case:', error);
        resultsContent.innerHTML = '<div class="alert alert-danger">Error evaluating case</div>';
    }
}

function displaySingleResult(result) {
    const resultsContent = document.getElementById('results-content');
    const isCorrect = result.action_correct;
    
    resultsContent.innerHTML = `
        <div class="action-result ${isCorrect ? 'correct' : 'incorrect'}">
            <div class="d-flex justify-content-between align-items-center mb-2">
                <span class="action-type">${result.action_taken}</span>
                <span class="badge ${isCorrect ? 'bg-success' : 'bg-danger'}">
                    ${isCorrect ? 'Correct' : 'Incorrect'}
                </span>
            </div>
            
            <div class="row mb-2">
                <div class="col-md-4">
                    <strong>Reward:</strong> ${result.reward.toFixed(3)}
                </div>
                <div class="col-md-4">
                    <strong>Expected:</strong> ${result.correct_action}
                </div>
                <div class="col-md-4">
                    <strong>Difficulty:</strong> ${result.case_details.difficulty}
                </div>
            </div>
            
            <div class="action-reason">
                <strong>Reasoning:</strong><br>
                ${result.reason}
            </div>
            
            <div class="action-message">
                <strong>Customer Message:</strong><br>
                ${result.message}
            </div>
        </div>
    `;
}

async function evaluateBatchCases() {
    const sampleSize = parseInt(document.getElementById('sample-size').value) || 10;
    
    // Show loading state
    const resultsDiv = document.getElementById('evaluation-results');
    const resultsContent = document.getElementById('results-content');
    resultsDiv.style.display = 'block';
    resultsContent.innerHTML = '<div class="text-center"><div class="spinner-border" role="status"></div><p class="mt-2">Running batch evaluation...</p></div>';
    
    try {
        const response = await fetch('/api/batch-evaluate', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ sample_size: sampleSize })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            displayBatchResults(data);
            loadEvaluationResults(); // Refresh results history
        } else {
            resultsContent.innerHTML = `<div class="alert alert-danger">Error: ${data.error}</div>`;
        }
    } catch (error) {
        console.error('Error running batch evaluation:', error);
        resultsContent.innerHTML = '<div class="alert alert-danger">Error running batch evaluation</div>';
    }
}

function displayBatchResults(data) {
    const resultsContent = document.getElementById('results-content');
    const metrics = data.metrics;
    
    resultsContent.innerHTML = `
        <div class="evaluation-summary">
            <h6>Batch Evaluation Summary</h6>
            <div class="row">
                <div class="col-md-6">
                    <div class="evaluation-metric">
                        <span class="metric-name">Total Cases:</span>
                        <span class="metric-score">${data.total_cases}</span>
                    </div>
                    <div class="evaluation-metric">
                        <span class="metric-name">Evaluation Time:</span>
                        <span class="metric-score">${data.evaluation_time.toFixed(2)}s</span>
                    </div>
                    <div class="evaluation-metric">
                        <span class="metric-name">Action Accuracy:</span>
                        <span class="metric-score">${(metrics.action_accuracy * 100).toFixed(1)}%</span>
                    </div>
                </div>
                <div class="col-md-6">
                    <div class="evaluation-metric">
                        <span class="metric-name">Easy Score:</span>
                        <span class="metric-score">${metrics.easy_score.toFixed(3)}</span>
                    </div>
                    <div class="evaluation-metric">
                        <span class="metric-name">Medium Score:</span>
                        <span class="metric-score">${metrics.medium_score.toFixed(3)}</span>
                    </div>
                    <div class="evaluation-metric">
                        <span class="metric-name">Hard Score:</span>
                        <span class="metric-score">${metrics.hard_score.toFixed(3)}</span>
                    </div>
                </div>
            </div>
            <div class="evaluation-metric mt-2">
                <span class="metric-name">Overall Score:</span>
                <span class="metric-score" style="font-size: 1.2em;">${metrics.overall_score.toFixed(3)}</span>
            </div>
        </div>
        
        <div class="mt-3">
            <h6>Performance Metrics</h6>
            <div class="row">
                <div class="col-md-4">
                    <div class="metric-card">
                        <div class="metric-value">${(metrics.reasoning_avg_score * 100).toFixed(1)}%</div>
                        <div class="metric-label">Reasoning Quality</div>
                    </div>
                </div>
                <div class="col-md-4">
                    <div class="metric-card">
                        <div class="metric-value">${(metrics.message_avg_score * 100).toFixed(1)}%</div>
                        <div class="metric-label">Message Quality</div>
                    </div>
                </div>
                <div class="col-md-4">
                    <div class="metric-card">
                        <div class="metric-value">${(metrics.appropriate_investigation * 100).toFixed(1)}%</div>
                        <div class="metric-label">Investigation Behavior</div>
                    </div>
                </div>
            </div>
        </div>
    `;
}

async function loadEvaluationResults() {
    try {
        const response = await fetch('/api/results');
        const data = await response.json();
        
        updateResultsHistory(data.results);
    } catch (error) {
        console.error('Error loading evaluation results:', error);
    }
}

function updateResultsHistory(results) {
    const historyDiv = document.getElementById('results-history');
    
    if (results.length === 0) {
        historyDiv.innerHTML = '<p class="text-muted">No evaluation results yet. Run an evaluation to see results here.</p>';
        return;
    }
    
    historyDiv.innerHTML = results.map(result => `
        <div class="card mb-3">
            <div class="card-header d-flex justify-content-between align-items-center">
                <span>${result.timestamp}</span>
                <span class="badge bg-primary">${result.total_cases} cases</span>
            </div>
            <div class="card-body">
                <div class="row">
                    <div class="col-md-3">
                        <div class="text-center">
                            <div class="metric-value">${result.metrics.overall_score.toFixed(3)}</div>
                            <div class="metric-label text-muted">Overall Score</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="text-center">
                            <div class="metric-value">${(result.metrics.action_accuracy * 100).toFixed(1)}%</div>
                            <div class="metric-label text-muted">Accuracy</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="text-center">
                            <div class="metric-value">${result.evaluation_time.toFixed(2)}s</div>
                            <div class="metric-label text-muted">Time</div>
                        </div>
                    </div>
                    <div class="col-md-3">
                        <div class="text-center">
                            <div class="metric-value">${result.agent_stats.total_requests}</div>
                            <div class="metric-label text-muted">API Calls</div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    `).join('');
}

async function exportResults() {
    try {
        const response = await fetch('/api/export/results');
        const data = await response.json();
        
        if (response.ok) {
            // Create and download JSON file
            const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `delivery_env_results_${new Date().toISOString().split('T')[0]}.json`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            URL.revokeObjectURL(url);
            
            showAlert('Results exported successfully!', 'success');
        } else {
            showAlert('No results to export', 'warning');
        }
    } catch (error) {
        console.error('Error exporting results:', error);
        showAlert('Error exporting results', 'danger');
    }
}

function updateAgentStatus(status) {
    const statusElement = document.getElementById('agent-status');
    
    if (status.configured) {
        statusElement.innerHTML = `
            <span class="status-indicator ${status.openai_available ? 'status-online' : 'status-warning'}"></span>
            ${status.model_name} ${status.openai_available ? '(Online)' : '(Mock)'}
        `;
    } else {
        statusElement.innerHTML = `
            <span class="status-indicator status-offline"></span>
            Not Configured
        `;
    }
}

function showAlert(message, type) {
    // Create alert element
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
    alertDiv.style.cssText = 'top: 20px; right: 20px; z-index: 9999; min-width: 300px;';
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    document.body.appendChild(alertDiv);
    
    // Auto-remove after 5 seconds
    setTimeout(() => {
        if (alertDiv.parentNode) {
            alertDiv.parentNode.removeChild(alertDiv);
        }
    }, 5000);
}

// Utility function for debouncing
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
