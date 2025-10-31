document.addEventListener("DOMContentLoaded", () => {
    loadPopularTopics();
    loadQueryHistory();
});

// Load Popular Topics from the API
async function loadPopularTopics() {
    const tableBody = document.getElementById("popular-topics-body");
    const loadingStatus = document.getElementById("popular-topics-loading");

    try {
        const response = await fetch("/api/analytics/popular");
        if (!response.ok) throw new Error("Failed to load popular topics");

        const topics = await response.json();
        tableBody.innerHTML = ""; // Clear loading row

        if (topics.length === 0) {
            tableBody.innerHTML = '<tr><td colspan="2">No popular topics found.</td></tr>';
        } else {
            topics.forEach(topic => {
                const row = `<tr>
                    <td>${escapeHTML(topic.query_text)}</td>
                    <td>${topic.count}</td>
                </tr>`;
                tableBody.innerHTML += row;
            });
        }
        loadingStatus.style.display = "none";

    } catch (error) {
        loadingStatus.textContent = `Error: ${error.message}`;
        loadingStatus.style.color = "red";
    }
}

// Load Recent Query History from the API
async function loadQueryHistory() {
    const historyList = document.getElementById("history-list");
    const loadingStatus = document.getElementById("history-loading");

    try {
        const response = await fetch("/api/queries/history");
        if (!response.ok) throw new Error("Failed to load query history");

        const history = await response.json();
        historyList.innerHTML = ""; // Clear loading message

        if (history.length === 0) {
            historyList.innerHTML = "<p>No query history found.</p>";
        } else {
            history.forEach(entry => {
                const entryCard = document.createElement("div");
                entryCard.className = "result-card";
                
                const timestamp = new Date(entry.timestamp).toLocaleString();
                const sources = entry.response_sources.join(", ") || "N/A";

                entryCard.innerHTML = `
                    <p><strong>Query:</strong> ${escapeHTML(entry.query_text)}</p>
                    <p><strong>Answer:</strong> ${escapeHTML(entry.response_answer)}</p>
                    <small>
                        <strong>Sources:</strong> ${escapeHTML(sources)} | 
                        <strong>Confidence:</strong> ${entry.response_confidence.toFixed(2)} | 
                        <strong>Time:</strong> ${timestamp}
                    </small>
                `;
                historyList.appendChild(entryCard);
            });
        }
        loadingStatus.style.display = "none";

    } catch (error) {
        loadingStatus.textContent = `Error: ${error.message}`;
        loadingStatus.style.color = "red";
    }
}

// Helper function to prevent XSS
// ... (all the code at the top of the file) ...

// Helper function to prevent XSS
function escapeHTML(str) {
    // --- THIS IS THE FIX ---
    // Check if str is null, undefined, or not a string.
    // If so, return an empty string.
    if (typeof str !== 'string' || !str) {
        return "";
    }
    // --- END OF FIX ---

    return str.replace(/[&<>"']/g, function(m) {
        return {
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            '"': '&quot;',
            "'": '&#39;'
        }[m];
    });
}