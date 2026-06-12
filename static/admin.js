// Admin Panel Controller with Authentication and Action handlers
const inquiriesTabBtn = document.getElementById('inquiriesTabBtn');
const configTabBtn = document.getElementById('configTabBtn');
const inquiriesTab = document.getElementById('inquiriesTab');
const configTab = document.getElementById('configTab');

const leadsTableBody = document.getElementById('leadsTableBody');
const totalLeadsCount = document.getElementById('totalLeadsCount');
const configForm = document.getElementById('configForm');
const coursesListContainer = document.getElementById('coursesListContainer');
const addCourseBtn = document.getElementById('addCourseBtn');
const exportBtn = document.getElementById('exportBtn');
const uploadLogoBtn = document.getElementById('uploadLogoBtn');
const logoUploadInput = document.getElementById('logoUploadInput');

let currentCourses = [];

// Handle Admin Password Auth
function getAuthHeader() {
    const password = localStorage.getItem('admin_password') || '';
    return { 'X-Admin-Password': password };
}

async function promptPassword() {
    const { value: password } = await Swal.fire({
        title: 'Admin Authorization',
        input: 'password',
        inputLabel: 'Enter Admin Password',
        inputPlaceholder: 'Password',
        allowOutsideClick: false,
        confirmButtonColor: '#18181b'
    });
    
    if (password !== undefined) {
        localStorage.setItem('admin_password', password);
        initializeAdmin();
    }
}

function handleAuthError() {
    localStorage.removeItem('admin_password');
    Swal.fire({
        title: 'Unauthorized',
        text: 'Invalid admin password.',
        icon: 'error',
        confirmButtonColor: '#18181b'
    }).then(() => {
        promptPassword();
    });
}

// Tab Switching
inquiriesTabBtn.addEventListener('click', () => {
    inquiriesTabBtn.classList.add('active');
    configTabBtn.classList.remove('active');
    inquiriesTab.classList.remove('hidden');
    configTab.classList.add('hidden');
    loadLeads();
});

configTabBtn.addEventListener('click', () => {
    configTabBtn.classList.add('active');
    inquiriesTabBtn.classList.remove('active');
    configTab.classList.remove('hidden');
    inquiriesTab.classList.add('hidden');
    loadConfig();
});

// Load Leads
async function loadLeads() {
    try {
        const response = await fetch('/api/leads', {
            headers: getAuthHeader()
        });
        
        if (response.status === 401) {
            handleAuthError();
            return;
        }
        if (!response.ok) throw new Error('Failed to fetch leads');
        
        const leads = await response.json();
        totalLeadsCount.innerText = leads.length;
        
        if (leads.length === 0) {
            leadsTableBody.innerHTML = `<tr><td colspan="6" style="text-align:center; color:var(--text-secondary);">No inquiries found.</td></tr>`;
            return;
        }

        leadsTableBody.innerHTML = leads.map(lead => {
            const date = lead.created_at ? new Date(lead.created_at).toLocaleString() : 'N/A';
            return `
                <tr>
                    <td style="font-family: monospace; color:#ffffff; font-weight:600;">${lead.inquiry_id || 'N/A'}</td>
                    <td>${escapeHtml(lead.name)}</td>
                    <td style="font-family: monospace;">${escapeHtml(lead.phone)}</td>
                    <td><span class="status-badge" style="background:rgba(255,255,255,0.06); border-radius:0.5rem; text-transform:none; font-size:0.8125rem; font-weight:600; padding:0.25rem 0.5rem;">${escapeHtml(lead.interested_course)}</span></td>
                    <td>${escapeHtml(lead.current_class)}</td>
                    <td style="color:var(--text-secondary); font-size:0.8125rem;">${date}</td>
                </tr>
            `;
        }).join('');
    } catch (err) {
        leadsTableBody.innerHTML = `<tr><td colspan="6" style="text-align:center; color:#f87171;">Error loading inquiries.</td></tr>`;
    }
}

// Export Leads to CSV
if (exportBtn) {
    exportBtn.addEventListener('click', async () => {
        try {
            const response = await fetch('/api/leads/export', {
                headers: getAuthHeader()
            });
            if (response.status === 401) {
                handleAuthError();
                return;
            }
            if (!response.ok) throw new Error('Failed to export CSV');
            
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `leads_${new Date().toISOString().slice(0,10)}.csv`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(url);
        } catch (err) {
            Swal.fire({ title: 'Error', text: 'Failed to download leads CSV.', icon: 'error' });
        }
    });
}

// Logo File Upload
if (uploadLogoBtn) {
    uploadLogoBtn.addEventListener('click', async () => {
        const file = logoUploadInput.files[0];
        if (!file) {
            Swal.fire({ text: 'Please select a logo image first.', icon: 'warning' });
            return;
        }
        
        const formData = new FormData();
        formData.append('logo', file);
        
        uploadLogoBtn.disabled = true;
        uploadLogoBtn.innerText = 'Uploading...';
        
        try {
            const headers = getAuthHeader();
            const response = await fetch('/api/logo', {
                method: 'POST',
                headers: headers,
                body: formData
            });
            
            if (response.status === 401) {
                handleAuthError();
                return;
            }
            if (response.ok) {
                Swal.fire({ title: 'Uploaded!', text: 'Institute logo updated successfully.', icon: 'success', confirmButtonColor: '#18181b' });
                loadLogo();
            } else {
                throw new Error('Upload failed');
            }
        } catch (err) {
            Swal.fire({ title: 'Error', text: 'Failed to upload logo.', icon: 'error' });
        } finally {
            uploadLogoBtn.disabled = false;
            uploadLogoBtn.innerText = 'Upload Logo';
        }
    });
}

// Load Configuration
async function loadConfig() {
    try {
        const response = await fetch('/api/config');
        if (!response.ok) throw new Error('Failed to fetch configuration');
        const config = await response.json();
        
        document.getElementById('cfgInstituteName').value = config.institute_name || '';
        document.getElementById('cfgContactEmail').value = config.contact_email || '';
        document.getElementById('cfgContactPhone').value = config.contact_phone || '';
        
        currentCourses = config.courses || [];
        renderCourses();
    } catch (err) {
        Swal.fire({ title: 'Error', text: 'Failed to load configuration.', icon: 'error' });
    }
}

// Render Courses list
function renderCourses() {
    coursesListContainer.innerHTML = '';
    currentCourses.forEach((course, idx) => {
        const card = document.createElement('div');
        card.className = 'course-config-card';
        card.innerHTML = `
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.5rem;">
                <span style="font-weight:600; font-size:0.875rem; color:#ffffff;">Course #${idx + 1}</span>
                <button type="button" class="clear-chat-btn delete-course-btn" data-index="${idx}" style="padding:0.25rem 0.5rem; width:auto; height:auto; font-size:0.75rem; border-color:#f87171; color:#f87171;">Delete</button>
            </div>
            <div style="display:grid; grid-template-columns: 1fr 1fr; gap:0.75rem; margin-bottom:0.5rem;">
                <div class="form-group" style="margin:0;">
                    <input type="text" class="course-name-input" placeholder="Course Name (e.g. JEE Prep)" value="${escapeHtml(course.name || '')}" required />
                </div>
                <div class="form-group" style="margin:0;">
                    <input type="text" class="course-fees-input" placeholder="Fees (e.g. INR 95,000)" value="${escapeHtml(course.fees || '')}" required />
                </div>
            </div>
            <div style="display:grid; grid-template-columns: 1fr 1fr; gap:0.75rem; margin-bottom:0.5rem;">
                <div class="form-group" style="margin:0;">
                    <input type="text" class="course-duration-input" placeholder="Duration (e.g. 1 Year)" value="${escapeHtml(course.duration || '')}" required />
                </div>
                <div class="form-group" style="margin:0;">
                    <input type="text" class="course-eligibility-input" placeholder="Eligibility (e.g. Class 12)" value="${escapeHtml(course.eligibility || '')}" required />
                </div>
            </div>
            <div class="form-group" style="margin:0;">
                <textarea class="course-desc-input" placeholder="Course Description..." rows="2" style="width:100%; background:rgba(255,255,255,0.02); border:1px solid var(--border); border-radius:0.75rem; padding:0.5rem 0.75rem; color:#ffffff; font-family:inherit; font-size:0.875rem; resize:none;" required>${escapeHtml(course.description || '')}</textarea>
            </div>
        `;
        coursesListContainer.appendChild(card);
    });

    // Hook up delete buttons
    document.querySelectorAll('.delete-course-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const index = parseInt(e.target.getAttribute('data-index'));
            currentCourses.splice(index, 1);
            renderCourses();
        });
    });
}

// Add Course
addCourseBtn.addEventListener('click', () => {
    saveCurrentInputsState();
    currentCourses.push({ name: '', description: '', fees: '', duration: '', eligibility: '' });
    renderCourses();
});

function saveCurrentInputsState() {
    const cards = document.querySelectorAll('.course-config-card');
    cards.forEach((card, idx) => {
        if (currentCourses[idx]) {
            currentCourses[idx].name = card.querySelector('.course-name-input').value.trim();
            currentCourses[idx].fees = card.querySelector('.course-fees-input').value.trim();
            currentCourses[idx].duration = card.querySelector('.course-duration-input').value.trim();
            currentCourses[idx].eligibility = card.querySelector('.course-eligibility-input').value.trim();
            currentCourses[idx].description = card.querySelector('.course-desc-input').value.trim();
        }
    });
}

// Save Configuration
configForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    saveCurrentInputsState();

    const configData = {
        institute_name: document.getElementById('cfgInstituteName').value.trim(),
        contact_email: document.getElementById('cfgContactEmail').value.trim(),
        contact_phone: document.getElementById('cfgContactPhone').value.trim(),
        courses: currentCourses
    };

    const submitBtn = configForm.querySelector('.inquiry-submit-btn');
    submitBtn.disabled = true;
    submitBtn.innerText = 'Saving...';

    try {
        const response = await fetch('/api/config', {
            method: 'POST',
            headers: { 
                'Content-Type': 'application/json',
                ...getAuthHeader()
            },
            body: JSON.stringify(configData)
        });
        
        if (response.status === 401) {
            handleAuthError();
            return;
        }
        if (response.ok) {
            Swal.fire({ title: 'Success!', text: 'Configuration and Course Knowledge Base saved.', icon: 'success', confirmButtonColor: '#18181b' });
        } else {
            throw new Error('Failed to save configuration');
        }
    } catch (err) {
        Swal.fire({ title: 'Error', text: 'Something went wrong while saving.', icon: 'error', confirmButtonColor: '#18181b' });
    } finally {
        submitBtn.disabled = false;
        submitBtn.innerText = 'Save Configuration';
    }
});

// Load Logo to dynamic background coverage
function loadLogo() {
    const avatar = document.querySelector('.avatar');
    if (avatar) {
        const img = new Image();
        img.src = '/logo.png';
        img.onload = () => {
            avatar.innerHTML = '';
            avatar.style.backgroundImage = "url('/logo.png?" + new Date().getTime() + "')";
            avatar.style.backgroundSize = 'cover';
            avatar.style.backgroundPosition = 'center';
            avatar.style.border = '1px solid var(--border)';
        };
    }
}

// Escape HTML utility
function escapeHtml(text) {
    if (!text) return '';
    return text.toString()
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

function initializeAdmin() {
    loadLeads();
    loadLogo();
}

// Initialize Admin Portal
const savedPass = localStorage.getItem('admin_password');
if (!savedPass) {
    promptPassword();
} else {
    initializeAdmin();
}
