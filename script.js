
const menuBtn = document.getElementById("menuBtn");
const nav = document.getElementById("nav");

menuBtn.addEventListener("click", () => {
    nav.classList.toggle("active");
});

nav.querySelectorAll("a").forEach(link => {
    link.addEventListener("click", () => {
        nav.classList.remove("active");
    });
});

document.getElementById("year").textContent = new Date().getFullYear();

const recentProductsGrid = document.getElementById("recentProducts");

if (recentProductsGrid) {
    async function loadRecentProducts() {
        const apiBase = "https://rissd-studio-api.onrender.com";

        try {
            const response = await fetch(`${apiBase}/api/products`);

            if (!response.ok) {
                throw new Error("Could not load products.");
            }

            const data = await response.json();
            const latestProducts = (data.products || []).slice(0, 3);

            recentProductsGrid.replaceChildren();

            if (latestProducts.length === 0) {
                const message = document.createElement("p");
                message.className = "no-products";
                message.textContent = "No products available yet.";
                recentProductsGrid.appendChild(message);
                return;
            }

            latestProducts.forEach(product => {
                const card = document.createElement("article");
                card.className = "card";

                const icon = document.createElement("div");
                icon.className = "card-icon";

                const icons = {
                    Apps: "📱",
                    Games: "🎮",
                    Websites: "🌐",
                    Tools: "🛠️"
                };

                icon.textContent = icons[product.category] || "📦";

                const name = document.createElement("h3");
                name.textContent = product.name || "Untitled Product";

                const description = document.createElement("p");
                description.textContent = product.description || "";

                const status = document.createElement("span");
                status.className = "status";
                status.textContent = product.status || "Coming Soon";

                card.append(icon, name, description, status);
                recentProductsGrid.appendChild(card);
            });

        } catch (error) {
            recentProductsGrid.replaceChildren();

            const message = document.createElement("p");
            message.className = "no-products";
            message.textContent = "Products could not be loaded. Please try again later.";
            recentProductsGrid.appendChild(message);
        }
    }

    loadRecentProducts();
}
