const API_BASE = "https://rissd-studio-api.onrender.com";


const productGrid = document.getElementById("productGrid");
const productSearch = document.getElementById("productSearch");
const categoryFilters = document.getElementById("categoryFilters");
const productDetail = document.getElementById("productDetail");

let products = [];
let selectedCategory = "All";

function renderProducts() {
    const searchText = productSearch.value.trim().toLowerCase();

    const filteredProducts = products.filter(product => {
        const matchesCategory =
            selectedCategory === "All" ||
            product.category === selectedCategory;

        const searchableText =
            `${product.name} ${product.category} ${product.description}`.toLowerCase();

        return matchesCategory && searchableText.includes(searchText);
    });

    productGrid.replaceChildren();

    if (filteredProducts.length === 0) {
        const message = document.createElement("p");
        message.className = "no-products";
        message.textContent = "No products found.";
        productGrid.appendChild(message);
        return;
    }

    filteredProducts.forEach(product => {
        const card = document.createElement("article");
        card.className = "product-card";

        const category = document.createElement("span");
        category.className = "product-category";
        category.textContent = product.category;

        const name = document.createElement("h2");
        name.textContent = product.name;

        const description = document.createElement("p");
        description.textContent = product.description;

        const status = document.createElement("span");
        status.className = "product-status";
        status.textContent = product.status;

        const button = document.createElement("button");
        button.className = "details-btn";
        button.textContent = "View Details";
        button.addEventListener("click", () => showDetails(product.id));

        card.append(category, name, description, status, button);

        if (product.status === "Available" && product.has_file) {
            const download = document.createElement("a");
            download.className = "download-btn";
            download.textContent = "Download";
            download.href =
                `${API_BASE}/api/products/${encodeURIComponent(product.id)}/download`;

            card.appendChild(download);
        }

        productGrid.appendChild(card);
    });
}

function showDetails(productId) {
    const product = products.find(item => item.id === productId);

    if (!product) return;

    document.getElementById("detailName").textContent = product.name;
    document.getElementById("detailDescription").textContent =
        product.details;

    document.getElementById("detailInfo").textContent =
        `Category: ${product.category} | Version: ${product.version}`;

    document.getElementById("detailStatus").textContent = product.status;

    productDetail.hidden = false;

    productDetail.scrollIntoView({
        behavior: "smooth",
        block: "center"
    });
}

productSearch.addEventListener("input", renderProducts);

categoryFilters.addEventListener("click", event => {
    const button = event.target.closest("button[data-category]");

    if (!button) return;

    selectedCategory = button.dataset.category;

    categoryFilters.querySelectorAll(".filter-btn").forEach(filter => {
        filter.classList.toggle("active", filter === button);
    });

    renderProducts();
});

document.getElementById("closeDetail").addEventListener("click", () => {
    productDetail.hidden = true;
});

async function loadProducts() {
    try {
        const response = await fetch(`${API_BASE}/api/products`);

        if (!response.ok) {
            throw new Error("Could not load products.");
        }

        const data = await response.json();
        products = data.products;

        renderProducts();
    } catch (error) {
        productGrid.textContent = "Products could not be loaded.";
    }
}

loadProducts();
