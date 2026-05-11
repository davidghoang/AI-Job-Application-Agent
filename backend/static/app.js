async function apiRequest(url, method = "GET", body = null) {
    const options = {
        method,
        headers: {
            "Content-Type": "application/json"
        }
    };

    if (body) {
        options.body = JSON.stringify(body);
    }

    const response = await fetch(url, options);
    const text = await response.text();

    try {
        return JSON.parse(text);
    } catch {
        return text;
    }
}

function showResult(elementId, data) {
    document.getElementById(elementId).textContent =
        typeof data === "string" ? data : JSON.stringify(data, null, 2);
}

async function createProfile() {
    const payload = {
        full_name: document.getElementById("profile-full-name").value,
        email: document.getElementById("profile-email").value,
        phone: document.getElementById("profile-phone").value,
        location: document.getElementById("profile-location").value,
        summary: document.getElementById("profile-summary").value,
        skills: document.getElementById("profile-skills").value,
        target_roles: document.getElementById("profile-target-roles").value,
        work_authorization: document.getElementById("profile-work-auth").value
    };

    const data = await apiRequest("/profiles", "POST", payload);
    showResult("profile-result", data);
}

async function createJobPosting() {
    const payload = {
        user_id: Number(document.getElementById("job-user-id").value),
        source_type: document.getElementById("job-source-type").value,
        source_url: document.getElementById("job-source-url").value || null,
        raw_text: document.getElementById("job-raw-text").value || null
    };

    const data = await apiRequest("/jobs", "POST", payload);
    showResult("job-result", data);
}

async function scoreApplication() {
    const payload = {
        user_id: Number(document.getElementById("app-user-id").value),
        resume_id: Number(document.getElementById("app-resume-id").value),
        job_posting_id: Number(document.getElementById("app-job-id").value)
    };

    const data = await apiRequest("/applications/score", "POST", payload);
    showResult("application-result", data);

    if (data.id) {
        document.getElementById("workflow-application-id").value = data.id;
    }
}

async function tailorApplication() {
    const applicationId = document.getElementById("workflow-application-id").value;
    const data = await apiRequest(`/applications/${applicationId}/tailor`, "POST");
    showResult("application-result", data);
}

async function generateResume() {
    const applicationId = document.getElementById("workflow-application-id").value;
    const data = await apiRequest(`/applications/${applicationId}/generate-resume`, "POST");
    showResult("application-result", data);
}

async function generateCoverLetter() {
    const applicationId = document.getElementById("workflow-application-id").value;
    const data = await apiRequest(`/applications/${applicationId}/generate-cover-letter`, "POST");
    showResult("application-result", data);
}

async function generateScreeningAnswers() {
    const applicationId = document.getElementById("workflow-application-id").value;
    const data = await apiRequest(`/applications/${applicationId}/generate-screening-answers`, "POST");
    showResult("application-result", data);
}

async function loadApplicationPackage() {
    const applicationId = document.getElementById("workflow-application-id").value;
    const data = await apiRequest(`/applications/${applicationId}/package`, "GET");
    showResult("application-result", data);
}

async function loadProfilesIntoSelect(selectId) {
    const profiles = await apiRequest("/profiles", "GET");
    const select = document.getElementById(selectId);

    if (!select) return;

    select.innerHTML = "";

    profiles.forEach(profile => {
        const option = document.createElement("option");
        option.value = profile.id;
        option.textContent = `${profile.id} - ${profile.full_name} (${profile.email})`;
        select.appendChild(option);
    });
}

async function loadResumesIntoSelect(selectId) {
    const resumes = await apiRequest("/resumes", "GET");
    const select = document.getElementById(selectId);

    if (!select) return;

    select.innerHTML = "";

    resumes.forEach(resume => {
        const option = document.createElement("option");
        option.value = resume.id;
        option.textContent = `${resume.id} - ${resume.version_name} (User ${resume.user_id})`;
        select.appendChild(option);
    });
}

async function loadJobsIntoSelect(selectId) {
    const jobs = await apiRequest("/jobs", "GET");
    const select = document.getElementById(selectId);

    if (!select) return;

    select.innerHTML = "";

    jobs.forEach(job => {
        const option = document.createElement("option");
        option.value = job.id;
        option.textContent = `${job.id} - ${job.title || "Untitled Job"} (${job.company || "Unknown Company"})`;
        select.appendChild(option);
    });
}

async function createResume() {
    const payload = {
        user_id: Number(document.getElementById("resume-user-id").value),
        latex_source: document.getElementById("resume-latex-source").value,
        version_name: document.getElementById("resume-version-name").value || "V1"
    };

    const data = await apiRequest("/resumes", "POST", payload);
    showResult("resume-result", data);
}

document.addEventListener("DOMContentLoaded", async () => {
    await loadProfilesIntoSelect("resume-user-id");

    await loadProfilesIntoSelect("app-user-id");
    await loadResumesIntoSelect("app-resume-id");
    await loadJobsIntoSelect("app-job-id");
    await loadApplicationsIntoSelect("saved-application-id");
});

async function loadApplicationsIntoSelect(selectId) {
    const applications = await apiRequest("/applications", "GET");
    const select = document.getElementById(selectId);

    if (!select) return;

    select.innerHTML = "";

    applications.forEach(app => {
        const option = document.createElement("option");
        option.value = app.id;
        option.textContent = `${app.id} - Score ${app.overall_score} - ${app.status}`;
        select.appendChild(option);
    });
}

function getCurrentApplicationId() {
    return document.getElementById("workflow-application-id").value;
}

async function useSavedApplication() {
    const selectedId = document.getElementById("saved-application-id").value;
    document.getElementById("workflow-application-id").value = selectedId;

    const data = await apiRequest(`/applications/${selectedId}`, "GET");
    showResult("application-result", data);
}

async function runFullWorkflow() {
    const resultBox = document.getElementById("application-result");

    resultBox.textContent = "Running full workflow...\n";

    const scoreData = await apiRequest("/applications/score", "POST", {
        user_id: Number(document.getElementById("app-user-id").value),
        resume_id: Number(document.getElementById("app-resume-id").value),
        job_posting_id: Number(document.getElementById("app-job-id").value)
    });

    if (!scoreData.id) {
        showResult("application-result", scoreData);
        return;
    }

    const applicationId = scoreData.id;
    document.getElementById("workflow-application-id").value = applicationId;

    resultBox.textContent += `Scored application ${applicationId}\n`;

    await apiRequest(`/applications/${applicationId}/tailor`, "POST");
    resultBox.textContent += "Generated tailoring suggestions\n";

    await apiRequest(`/applications/${applicationId}/generate-resume`, "POST");
    resultBox.textContent += "Generated tailored resume\n";

    await apiRequest(`/applications/${applicationId}/generate-cover-letter`, "POST");
    resultBox.textContent += "Generated cover letter\n";

    await apiRequest(`/applications/${applicationId}/generate-screening-answers`, "POST");
    resultBox.textContent += "Generated screening answers\n";

    const packageData = await apiRequest(`/applications/${applicationId}/package`, "GET");
    showResult("application-result", packageData);

    await loadApplicationsIntoSelect("saved-application-id");
}

function downloadResumeFile() {
    const id = getCurrentApplicationId();
    window.open(`/applications/${id}/resume-file`, "_blank");
}

function downloadCoverLetterFile() {
    const id = getCurrentApplicationId();
    window.open(`/applications/${id}/cover-letter-file`, "_blank");
}

function downloadScreeningAnswersFile() {
    const id = getCurrentApplicationId();
    window.open(`/applications/${id}/screening-answers-file`, "_blank");
}

function downloadPackageFile() {
    const id = getCurrentApplicationId();
    window.open(`/applications/${id}/package-file`, "_blank");
}