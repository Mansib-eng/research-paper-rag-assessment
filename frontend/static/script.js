document.addEventListener("DOMContentLoaded", () => {
    const uploadForm = document.getElementById("upload-form");
    const fileInput = document.getElementById("file-input");
    const uploadStatus = document.getElementById("upload-status");

    const queryForm = document.getElementById("query-form");
    const questionInput = document.getElementById("question-input");
    const queryStatus = document.getElementById("query-status");
    const queryResult = document.getElementById("query-result");
    const answerText = document.getElementById("answer-text");
    const citationsList = document.getElementById("citations-list");

    // Handle Paper Upload
    uploadForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        uploadStatus.textContent = "Uploading and processing...";
        uploadStatus.style.color = "#3498db";

        const formData = new FormData();
        formData.append("file", fileInput.files[0]);

        try {
            const response = await fetch("/api/papers/upload", {
                method: "POST",
                body: formData,
            });

            const result = await response.json();

            if (!response.ok) {
                throw new Error(result.detail || "Upload failed");
            }

            uploadStatus.textContent = `Success! Paper '${result.title}' (ID: ${result.paper_id}) uploaded.`;
            uploadStatus.style.color = "green";
            fileInput.value = ""; // Clear the file input

        } catch (error) {
            uploadStatus.textContent = `Error: ${error.message}`;
            uploadStatus.style.color = "red";
        }
    });

    // Handle Query
    queryForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        queryStatus.textContent = "Thinking...";
        queryStatus.style.color = "#3498db";
        queryResult.style.display = "none";

        try {
            const response = await fetch("/api/query", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({
                    question: questionInput.value,
                     top_k: 50 // You can make this an input field if you want!
                }),
            });

            const result = await response.json();

            if (!response.ok) {
                throw new Error(result.detail || "Query failed");
            }

            // Populate the result card
            answerText.textContent = result.answer;
            citationsList.innerHTML = ""; // Clear old citations

            if (result.citations.length > 0) {
                result.citations.forEach(cite => {
                    const li = document.createElement("li");
                    li.textContent = `"${cite.paper_title}" (Page ${cite.page}, Section: ${cite.section || 'N/A'}) - Score: ${cite.relevance_score.toFixed(2)}`;
                    citationsList.appendChild(li);
                });
            } else {
                citationsList.innerHTML = "<li>No direct sources found in the context.</li>";
            }
            
            queryResult.style.display = "block";
            queryStatus.textContent = "";

        } catch (error) {
            queryStatus.textContent = `Error: ${error.message}`;
            queryStatus.style.color = "red";
        }
    });
});