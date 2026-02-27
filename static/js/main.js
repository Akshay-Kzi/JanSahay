document.addEventListener("DOMContentLoaded", () => {

    // Tab Switching
    const nlpTabBtn = document.getElementById('nlp-tab-btn');
    const formTabBtn = document.getElementById('form-tab-btn');
    const nlpTab = document.getElementById('nlp-tab');
    const formTab = document.getElementById('form-tab');

    nlpTabBtn.addEventListener('click', () => {
        nlpTabBtn.classList.add('active');
        formTabBtn.classList.remove('active');
        nlpTab.classList.add('active');
        formTab.classList.remove('active');
    });

    formTabBtn.addEventListener('click', () => {
        formTabBtn.classList.add('active');
        nlpTabBtn.classList.remove('active');
        formTab.classList.add('active');
        nlpTab.classList.remove('active');
    });

    // Form Handling
    const searchBtn = document.getElementById('find-schemes-btn');

    searchBtn.addEventListener('click', async () => {
        let profile = {};

        searchBtn.disabled = true;
        searchBtn.innerText = "Processing...";

        // Determine active tab
        if (nlpTab.classList.contains('active')) {
            const text = document.getElementById('nlp-input').value;
            if (!text) {
                alert("Please enter your details.");
                searchBtn.disabled = false;
                searchBtn.innerText = "Find Eligible Schemes";
                return;
            }

            // Call NLP parser first
            try {
                const response = await fetch('/api/profile/nlp', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ text: text })
                });
                profile = await response.json();

                // Pre-fill the structured form to show what was extracted
                document.getElementById('age').value = profile.age || '';
                document.getElementById('state').value = profile.state || '';
                document.getElementById('income').value = profile.income || '';
                document.getElementById('crop').value = profile.crop || '';
                document.getElementById('land_owner').value = profile.land_owner ? 'true' : 'false';
            } catch (e) {
                console.error("NLP parsing error", e);
            }
        } else {
            profile = {
                age: document.getElementById('age').value,
                state: document.getElementById('state').value,
                income: document.getElementById('income').value,
                crop: document.getElementById('crop').value,
                land_owner: document.getElementById('land_owner').value
            };
        }

        // Call Data.gov API concurrently while getting schemes
        if (profile.state && profile.crop) {
            updateMandiWidget(profile.state, profile.crop);
        }

        // Fetch Schemes
        try {
            const response = await fetch('/api/schemes', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(profile)
            });
            const data = await response.json();
            renderSchemes(data.schemes, data.ineligible);
        } catch (e) {
            console.error("Error fetching schemes", e);
            document.getElementById('schemes-container').innerHTML = "<p>Error loading schemes. Please try again.</p>";
            document.getElementById('ineligible-schemes-container').innerHTML = "";
            document.getElementById('ineligible-header').style.display = 'none';
        } finally {
            searchBtn.disabled = false;
            searchBtn.innerText = "Find Eligible Schemes";
        }
    });

    // Render Schemes
    function renderSchemes(schemes, ineligible) {
        const container = document.getElementById('schemes-container');
        const inelContainer = document.getElementById('ineligible-schemes-container');
        const inelHeader = document.getElementById('ineligible-header');
        document.getElementById('results-section').style.display = 'block';

        if (schemes.length === 0) {
            container.innerHTML = "<p>No eligible schemes found for your profile.</p>";
        } else {
            let html = '';
            schemes.forEach(scheme => {
                let docsHtml = scheme.required_documents.map(d => `<span class="doc-pill"><i class="fas fa-file-alt"></i> ${d}</span>`).join('');
                let aiHtml = scheme.ai_explanation ? `<div style="background:#f4f9f5; border-left:3px solid var(--success); padding:10px; margin-top:10px; font-size:0.9rem;"><strong><i class="fas fa-robot"></i> AI Analysis:</strong> ${scheme.ai_explanation} <span class="ai-badge"><i class="fas fa-sparkles"></i> AI Enhanced</span></div>` : '';

                html += `
                <div class="scheme-card">
                    <div class="scheme-header">
                        <div>
                            <div class="scheme-name">${scheme.name}</div>
                            <div class="scheme-desc">${scheme.description}</div>
                        </div>
                        <button class="btn btn-primary" onclick="openApplyModal('${encodeURIComponent(JSON.stringify(scheme))}')">Apply Now</button>
                    </div>
                    ${aiHtml}
                    <div class="scheme-details" style="margin-top:15px;">
                        <div><strong>Benefits:</strong> <br> ${scheme.benefits}</div>
                        <div><strong>Processing Time:</strong> <br> ${scheme.estimated_processing_time}</div>
                    </div>
                    <div>
                        <strong>Required Documents:</strong><br>
                        ${docsHtml}
                    </div>
                </div>`;
            });
            container.innerHTML = html;
        }

        if (ineligible && ineligible.length > 0) {
            let iHtml = '';
            ineligible.forEach(scheme => {
                let rHtml = scheme.ai_ineligibility_reason ? `<div style="background:#fcf4f4; border-left:3px solid var(--danger); padding:10px; margin-top:10px; font-size:0.9rem;"><strong><i class="fas fa-robot"></i> AI Reason:</strong> ${scheme.ai_ineligibility_reason} <span class="ai-badge"><i class="fas fa-sparkles"></i> AI Enhanced</span></div>` : '';
                iHtml += `
                <div class="scheme-card" style="opacity:0.75; border-left-color:var(--text-muted);">
                    <div class="scheme-header">
                        <div>
                            <div class="scheme-name" style="color:var(--text-muted);">${scheme.name}</div>
                            <div class="scheme-desc">${scheme.description}</div>
                        </div>
                    </div>
                    ${rHtml}
                </div>`;
            });
            inelContainer.innerHTML = iHtml;
            if (inelHeader) inelHeader.style.display = 'block';
        } else {
            if (inelContainer) inelContainer.innerHTML = '';
            if (inelHeader) inelHeader.style.display = 'none';
        }

        // Scroll to results
        document.getElementById('results-section').scrollIntoView({ behavior: 'smooth' });
    }

    // Modal Handling
    const modal = document.getElementById('apply-modal');
    const closeModal = document.querySelector('.close-btn');

    closeModal.addEventListener('click', () => {
        modal.classList.remove('active');
    });

    window.openApplyModal = async function (schemeStr) {
        const scheme = JSON.parse(decodeURIComponent(schemeStr));

        document.getElementById('modal-scheme-title').innerText = scheme.name;

        const stepsContainer = document.getElementById('modal-steps');
        stepsContainer.innerHTML = '<li><i class="fas fa-spinner fa-spin"></i> Loading simple steps via AI...</li>';

        // Reset view quickly
        document.getElementById('modal-application-view').style.display = 'block';
        document.getElementById('modal-success-view').style.display = 'none';
        modal.classList.add('active');

        // Fetch simplified steps
        let stepsToRender = scheme.application_steps;
        let aiEnhanced = false;
        try {
            const resp = await fetch('/api/simplify-steps', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ steps: scheme.application_steps })
            });
            const stepsData = await resp.json();
            stepsToRender = stepsData.steps;
            aiEnhanced = stepsData._ai_enhanced;
        } catch (e) {
            console.error(e);
        }

        stepsContainer.innerHTML = '';
        if (aiEnhanced) {
            let badgeLi = document.createElement('li');
            badgeLi.style.listStyle = 'none';
            badgeLi.innerHTML = `<span class="ai-badge" style="margin-left:0; margin-bottom:10px;"><i class="fas fa-sparkles"></i> AI Simplified Steps</span>`;
            stepsContainer.appendChild(badgeLi);
        }

        stepsToRender.forEach((step, index) => {
            let li = document.createElement('li');
            li.innerHTML = `<strong>Step ${index + 1}:</strong> ${step}`;
            stepsContainer.appendChild(li);
        });

        document.getElementById('modal-portal-link').href = scheme.official_portal_link;
        document.getElementById('modal-portal-link').innerText = scheme.official_portal_link;

        const submitBtn = document.getElementById('modal-submit-btn');
        submitBtn.onclick = function () { submitApplication(scheme.id, scheme.name); };
    };

    // Simulate Submission
    async function submitApplication(schemeId, schemeName) {
        const btn = document.getElementById('modal-submit-btn');
        btn.disabled = true;
        btn.innerText = "Submitting...";

        try {
            const response = await fetch('/api/apply', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ scheme_id: schemeId, scheme_name: schemeName })
            });
            const data = await response.json();

            if (data.success) {
                document.getElementById('modal-application-view').style.display = 'none';
                document.getElementById('modal-success-view').style.display = 'block';
                document.getElementById('success-app-id').innerText = data.application_id;
            }
        } catch (e) {
            console.error(e);
            alert("Error submitting application.");
        } finally {
            btn.disabled = false;
            btn.innerText = "Simulate Application Submission";
        }
    }

    // Status Check
    document.getElementById('check-status-btn').addEventListener('click', async () => {
        const appId = document.getElementById('tracking-id').value.trim();
        if (!appId) {
            alert("Please enter an Application ID.");
            return;
        }

        const btn = document.getElementById('check-status-btn');
        btn.disabled = true;
        btn.innerText = "Checking...";

        try {
            const response = await fetch(`/api/status/${appId}`);
            const data = await response.json();

            const trackBox = document.getElementById('track-result');
            if (data.success) {
                trackBox.innerHTML = `
                    <h4>Status: <span class="badge badge-warning">${data.data.status}</span></h4>
                    <p style="margin-top: 5px;"><strong>Scheme:</strong> ${data.data.scheme_name}</p>
                    <p><strong>Applied On:</strong> ${new Date(data.data.date_applied).toLocaleDateString()}</p>
                    <p><strong>Est. Time Remaining:</strong> ${data.data.estimated_remaining}</p>
                `;
                trackBox.classList.add('visible');
            } else {
                trackBox.innerHTML = `<p style="color:var(--danger)"><i class="fas fa-exclamation-circle"></i> Application ID not found.</p>`;
                trackBox.classList.add('visible');
            }
        } catch (e) {
            console.error(e);
        } finally {
            btn.disabled = false;
            btn.innerText = "Check Status";
        }
    });

    // Mandi API Widget Update
    async function updateMandiWidget(state, crop) {
        const widget = document.getElementById('mandi-widget');
        const widgetText = document.getElementById('mandi-text');

        widget.classList.add('visible');
        widgetText.innerText = "Fetching live market data...";

        try {
            const response = await fetch(`/api/mandi-price?state=${encodeURIComponent(state)}&crop=${encodeURIComponent(crop)}`);
            const data = await response.json();

            if (data.success) {
                widgetText.innerHTML = `<i class="fas fa-check-circle" style="color: var(--success)"></i> ${data.message}`;
            } else {
                widgetText.innerHTML = `<i class="fas fa-info-circle"></i> ${data.message}`;
            }
        } catch (e) {
            widgetText.innerHTML = `<i class="fas fa-info-circle"></i> Live market data currently unavailable.`;
        }
    }
});
