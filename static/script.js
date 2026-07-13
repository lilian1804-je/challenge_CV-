document.addEventListener("DOMContentLoaded", () => {
    const dropZone = document.getElementById("drop-zone");
    const fileInput = document.getElementById("cv_file");
    const fileNameDisplay = document.getElementById("file-name-display");
    const form = document.getElementById("search-form");
    
    const resultContainer = document.getElementById("result-container");
    const loadingState = document.getElementById("loading");
    const successState = document.getElementById("success-state");
    const errorState = document.getElementById("error-state");
    
    const resultMessage = document.getElementById("result-message");
    const errorMessage = document.getElementById("error-message");
    const downloadBtn = document.getElementById("download-btn");

    // Drag and drop functionality
    dropZone.addEventListener("click", () => {
        fileInput.click();
    });

    dropZone.addEventListener("dragover", (e) => {
        e.preventDefault();
        dropZone.classList.add("drop-zone--over");
    });

    ["dragleave", "dragend"].forEach(type => {
        dropZone.addEventListener(type, (e) => {
            dropZone.classList.remove("drop-zone--over");
        });
    });

    dropZone.addEventListener("drop", (e) => {
        e.preventDefault();
        dropZone.classList.remove("drop-zone--over");

        if (e.dataTransfer.files.length) {
            fileInput.files = e.dataTransfer.files;
            updateFileName(fileInput.files[0].name);
        }
    });

    fileInput.addEventListener("change", () => {
        if (fileInput.files.length > 0) {
            updateFileName(fileInput.files[0].name);
        }
    });

    function updateFileName(name) {
        fileNameDisplay.textContent = `Fichier sélectionné : ${name}`;
    }

    // Form submission
    form.addEventListener("submit", async (e) => {
        e.preventDefault();
        
        if (fileInput.files.length === 0) {
            showError("Veuillez sélectionner un CV.");
            return;
        }

        const formData = new FormData(form);

        // UI Updates
        resultContainer.classList.remove("hidden");
        loadingState.classList.remove("hidden");
        successState.classList.add("hidden");
        errorState.classList.add("hidden");
        
        // Scroll to result
        resultContainer.scrollIntoView({ behavior: 'smooth' });

        try {
            const response = await fetch('/api/search', {
                method: 'POST',
                body: formData
            });

            const data = await response.json();

            if (response.ok && data.success) {
                showSuccess(data.message, data.download_url);
            } else {
                showError(data.error || "Une erreur s'est produite lors de la recherche.");
            }
        } catch (error) {
            console.error("Erreur:", error);
            showError("Impossible de contacter le serveur.");
        }
    });

    function showSuccess(message, url) {
        loadingState.classList.add("hidden");
        successState.classList.remove("hidden");
        errorState.classList.add("hidden");
        
        resultMessage.textContent = message;
        downloadBtn.href = url;
    }

    function showError(message) {
        loadingState.classList.add("hidden");
        successState.classList.add("hidden");
        errorState.classList.remove("hidden");
        
        errorMessage.textContent = message;
    }

    // Analysis functionality
    const analyzeBtn = document.getElementById("analyze-btn");
    const infoSecteurBox = document.getElementById("info-secteur-box");
    const infoSecteurContent = document.getElementById("info-secteur-content");

    analyzeBtn.addEventListener("click", async () => {
        if (fileInput.files.length === 0) {
            alert("Veuillez sélectionner un CV avant d'analyser.");
            return;
        }

        const secteursVal = document.getElementById("secteurs").value;
        if (!secteursVal.trim()) {
            alert("Veuillez renseigner vos secteurs avant d'analyser.");
            return;
        }

        const formData = new FormData(form);
        analyzeBtn.textContent = "Analyse en cours...";
        analyzeBtn.disabled = true;

        try {
            const response = await fetch('/api/analyze', {
                method: 'POST',
                body: formData
            });

            const data = await response.json();

            if (response.ok && data.success) {
                renderAnalysis(data.analysis);
                infoSecteurBox.classList.remove("hidden");
            } else {
                alert(data.error || "Erreur lors de l'analyse");
            }
        } catch (error) {
            console.error("Erreur:", error);
            alert("Impossible de contacter le serveur.");
        } finally {
            analyzeBtn.textContent = "Analyser mon profil 💡";
            analyzeBtn.disabled = false;
        }
    });

    function renderAnalysis(analysis) {
        let html = "";
        
        if (analysis.missing_keywords && analysis.missing_keywords.length > 0) {
            html += `<div class="info-item">
                        <h4>🔑 Mots-clés manquants recommandés</h4>
                        <div>`;
            analysis.missing_keywords.forEach(kw => {
                html += `<span class="keyword-badge">${kw}</span>`;
            });
            html += `   </div>
                     </div>`;
        }

        if (analysis.certifications && analysis.certifications.length > 0) {
            html += `<div class="info-item">
                        <h4>📜 Certifications à envisager</h4>
                        <p>${analysis.certifications.join('<br>')}</p>
                     </div>`;
        }

        if (analysis.tips && analysis.tips.length > 0) {
            html += `<div class="info-item">
                        <h4>💡 Astuces Profil</h4>
                        <p>${analysis.tips.join('<br><br>')}</p>
                     </div>`;
        }

        if (html === "") {
            html = "<p>Votre profil semble bien correspondre aux secteurs choisis !</p>";
        }

        infoSecteurContent.innerHTML = html;
    }

    // Modal functionality
    const methodLink = document.getElementById("method-link");
    const methodModal = document.getElementById("method-modal");
    const closeModal = document.getElementById("close-modal");

    methodLink.addEventListener("click", (e) => {
        e.preventDefault();
        methodModal.classList.remove("hidden");
    });

    closeModal.addEventListener("click", () => {
        methodModal.classList.add("hidden");
    });

    // Close modal when clicking outside of it
    methodModal.addEventListener("click", (e) => {
        if (e.target === methodModal) {
            methodModal.classList.add("hidden");
        }
    });
});
