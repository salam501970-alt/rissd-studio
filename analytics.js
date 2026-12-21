
async function trackPageView() {
    try {
        await fetch("/api/analytics", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                event: "page_view",
                page: window.location.pathname
            }),
            keepalive: true
        });
    } catch (error) {
        console.warn("Analytics unavailable.");
    }
}

trackPageView();
