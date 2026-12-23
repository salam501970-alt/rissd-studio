const API_BASE = "https://rissd-studio-api.onrender.com";


const loginPanel = document.getElementById("loginPanel");
const dashboardPanel = document.getElementById("dashboardPanel");
const loginForm = document.getElementById("loginForm");

let csrfToken = "";
let products = [];

async function api(url, options = {}) {
    const headers = { ...(options.headers || {}) };

    if (
        options.body &&
        !(options.body instanceof FormData) &&
        !headers["Content-Type"]
    ) {
        headers["Content-Type"] = "application/json";
    }

    if (
        options.method &&
        options.method !== "GET" &&
        csrfToken
    ) {
        headers["X-CSRF-Token"] = csrfToken;
    }

    const response = await fetch(`${API_BASE}${url}`, {
        ...options,
        headers,
        credentials: "include"
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
        throw new Error(data.error || "Request failed.");
    }

    return data;
}

function showLogin() {
    loginPanel.hidden = false;
    dashboardPanel.hidden = true;
}

function showDashboard() {
    loginPanel.hidden = true;
    dashboardPanel.hidden = false;
}

async function checkSession() {
    try {
        const data = await api("/api/admin/session");

        if (!data.authenticated) {
            showLogin();
            return;
        }

        csrfToken = data.csrf_token;
        showDashboard();
        await loadDashboard();
    } catch (error) {
        showLogin();
    }
}

loginForm.addEventListener("submit", async event => {
    event.preventDefault();

    const password = document.getElementById("adminPassword").value;
    const errorBox = document.getElementById("loginError");

    errorBox.textContent = "";

    try {
        const data = await api("/api/admin/login", {
            method: "POST",
            body: JSON.stringify({ password })
        });

        csrfToken = data.csrf_token;
        document.getElementById("adminPassword").value = "";

        showDashboard();
        await loadDashboard();
    } catch (error) {
        errorBox.textContent = error.message;
    }
});

document.getElementById("logoutButton").addEventListener("click", async () => {
    try {
        await api("/api/admin/logout", {
            method: "POST"
        });
    } catch (error) {
        document.getElementById("dashboardStatus").textContent = error.message;
    }

    csrfToken = "";
    showLogin();
});

async function loadDashboard() {
    try {
        await Promise.all([
            loadProducts(),
            loadMessages(),
            loadStats(),
            loadAnalytics()
        ]);

        document.getElementById("dashboardStatus").textContent =
            "Dashboard connected successfully.";
    } catch (error) {
        document.getElementById("dashboardStatus").textContent = error.message;
    }
}

async function loadStats() {
    const data = await api("/api/admin/stats");

    document.getElementById("totalProducts").textContent = data.products;
    document.getElementById("totalMessages").textContent = data.messages;
}

async function loadProducts() {
    const data = await api("/api/products");
    products = data.products;

    const container = document.getElementById("adminProductList");
    container.replaceChildren();

    products.forEach(product => {
        const item = document.createElement("article");
        item.className = "admin-item";

        const heading = document.createElement("h3");
        heading.textContent = product.name;

        const description = document.createElement("p");
        description.textContent =
            `${product.category} • ${product.status} • v${product.version}`;

        const actions = document.createElement("div");
        actions.className = "item-actions";

        const edit = document.createElement("button");
        edit.type = "button";
        edit.textContent = "Edit";
        edit.addEventListener("click", () => editProduct(product.id));

        const remove = document.createElement("button");
        remove.type = "button";
        remove.textContent = "Delete";
        remove.className = "delete-button";
        remove.addEventListener("click", () => removeProduct(product.id));

        actions.append(edit, remove);
        item.append(heading, description, actions);
        container.appendChild(item);
    });
}

function editProduct(productId) {
    const product = products.find(item => item.id === productId);

    if (!product) return;

    document.getElementById("productId").value = product.id;
    document.getElementById("productName").value = product.name;
    document.getElementById("productCategory").value = product.category;
    document.getElementById("productDescription").value = product.description;
    document.getElementById("productStatus").value = product.status;
    document.getElementById("productVersion").value = product.version;
    document.getElementById("productDetails").value = product.details;

    const actions = product.actions || {};
    document.getElementById("showDownload").checked =
        actions.download !== false;
    document.getElementById("showVisit").checked =
        Boolean(actions.visit?.enabled);
    document.getElementById("visitUrl").value =
        actions.visit?.url || "";
    document.getElementById("showTry").checked =
        Boolean(actions.try?.enabled);
    document.getElementById("tryUrl").value =
        actions.try?.url || "";
    document.getElementById("showPlay").checked =
        Boolean(actions.play?.enabled);
    document.getElementById("playUrl").value =
        actions.play?.url || "";

    document.getElementById("productFile").value = "";

    document.getElementById("saveProductButton").textContent = "Update Product";

    document.getElementById("productForm").scrollIntoView({
        behavior: "smooth"
    });
}

function clearProductForm() {
    document.getElementById("productForm").reset();
    document.getElementById("productId").value = "";
    document.getElementById("productVersion").value = "0.1.0";
    document.getElementById("saveProductButton").textContent = "Add Product";
}

document.getElementById("cancelEditButton").addEventListener(
    "click",
    clearProductForm
);

document.getElementById("productForm").addEventListener(
    "submit",
    async event => {
        event.preventDefault();

        const idField = document.getElementById("productId");
        const existingId = idField.value;

        const name = document.getElementById("productName").value.trim();

        const data = {
            id: existingId || name.toLowerCase()
                .replace(/[^a-z0-9]+/g, "-")
                .replace(/^-|-$/g, ""),
            name,
            category: document.getElementById("productCategory").value,
            description: document.getElementById("productDescription").value.trim(),
            status: document.getElementById("productStatus").value,
            version: document.getElementById("productVersion").value.trim(),
            details: document.getElementById("productDetails").value.trim(),
            actions: {
                download: document.getElementById("showDownload").checked,
                visit: {
                    enabled: document.getElementById("showVisit").checked,
                    url: document.getElementById("visitUrl").value.trim()
                },
                try: {
                    enabled: document.getElementById("showTry").checked,
                    url: document.getElementById("tryUrl").value.trim()
                },
                play: {
                    enabled: document.getElementById("showPlay").checked,
                    url: document.getElementById("playUrl").value.trim()
                }
            }
        };

        const fileInput = document.getElementById("productFile");
        const selectedFile = fileInput.files[0];
        const message = document.getElementById("productMessage");
        const saveButton = document.getElementById("saveProductButton");

        if (selectedFile && selectedFile.size > 20 * 1024 * 1024) {
            message.textContent = "File is too large. Maximum size is 20 MB.";
            return;
        }

        saveButton.disabled = true;
        message.textContent = "Saving product...";

        try {
            const url = existingId
                ? `/api/products/${encodeURIComponent(existingId)}`
                : "/api/products";

            await api(url, {
                method: existingId ? "PUT" : "POST",
                body: JSON.stringify(data)
            });

            if (selectedFile) {
                message.textContent = "Product saved. Uploading file...";

                const formData = new FormData();
                formData.append("file", selectedFile);

                await api(
                    `/api/admin/products/${encodeURIComponent(data.id)}/upload`,
                    {
                        method: "POST",
                        body: formData
                    }
                );
            }

            message.textContent = selectedFile
                ? "Product and file saved successfully."
                : "Product saved successfully.";

            clearProductForm();

            await Promise.all([
                loadProducts(),
                loadStats(),
                loadAnalytics()
            ]);
        } catch (error) {
            message.textContent = error.message;
        } finally {
            saveButton.disabled = false;
        }
    }
);

async function removeProduct(productId) {
    if (!confirm("Delete this product and its uploaded file?")) {
        return;
    }

    try {
        await api(
            `/api/products/${encodeURIComponent(productId)}`,
            {
                method: "DELETE"
            }
        );

        document.getElementById("productMessage").textContent =
            "Product deleted successfully.";

        await Promise.all([
            loadProducts(),
            loadStats(),
            loadAnalytics()
        ]);
    } catch (error) {
        document.getElementById("productMessage").textContent = error.message;
    }
}

async function loadMessages() {
    const data = await api("/api/admin/messages");
    const container = document.getElementById("adminMessages");

    container.replaceChildren();

    if (!data.messages.length) {
        const empty = document.createElement("p");
        empty.className = "admin-muted";
        empty.textContent = "No contact messages yet.";
        container.appendChild(empty);
        return;
    }

    data.messages.forEach(message => {
        const item = document.createElement("article");
        item.className = "admin-item";

        const heading = document.createElement("h3");
        heading.textContent = message.subject;

        const sender = document.createElement("p");
        sender.textContent = `${message.name} (${message.email})`;

        const body = document.createElement("p");
        body.textContent = message.message;

        const date = document.createElement("p");
        date.textContent = message.created_at || "";

        item.append(heading, sender, body, date);
        container.appendChild(item);
    });
}

async function loadAnalytics() {
    const data = await api("/api/admin/analytics");
    const analytics = data.analytics;

    document.getElementById("analyticsEvents").textContent =
        analytics.total_events;

    document.getElementById("analyticsDownloads").textContent =
        analytics.total_downloads;

    const container = document.getElementById("analyticsPages");
    container.replaceChildren();

    if (!analytics.top_pages.length) {
        const empty = document.createElement("p");
        empty.className = "admin-muted";
        empty.textContent = "No page views recorded yet.";
        container.appendChild(empty);
        return;
    }

    analytics.top_pages.forEach(item => {
        const row = document.createElement("article");
        row.className = "admin-item";

        const page = document.createElement("p");
        page.textContent = item.page;

        const views = document.createElement("strong");
        views.textContent = `${item.views} views`;

        row.append(page, views);
        container.appendChild(row);
    });
}

document.getElementById("refreshMessagesButton").addEventListener(
    "click",
    async () => {
        try {
            await loadMessages();
            await loadStats();
        } catch (error) {
            document.getElementById("dashboardStatus").textContent =
                error.message;
        }
    }
);

document.getElementById("refreshAnalyticsButton").addEventListener(
    "click",
    async () => {
        try {
            await loadAnalytics();
        } catch (error) {
            document.getElementById("dashboardStatus").textContent =
                error.message;
        }
    }
);

checkSession();
