const API = "/api";

// Navigate between sections
function showPage(page) {
    document.querySelectorAll(".page").forEach(section => {
        section.hidden = section.id !== page;
    });

    if (page === "loans") {
        loadLoans();
    }
}

document.querySelectorAll("[data-page]").forEach(button => {
    button.onclick = () => showPage(button.dataset.page);
});


// Communicate with backend
async function request(endpoint, method = "GET", data = null) {
    const options = { method };

    if (data !== null) {
        options.headers = {
            "Content-Type": "application/json"
        };

        options.body = JSON.stringify(data);
    }

    const response = await fetch(API + endpoint, options);

    if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
    }

    if (response.status === 204) return null;

    return response.json();
}


// Create HTML elements
function addText(parent, tag, text, className = "") {
    const element = document.createElement(tag);

    element.textContent = text;
    element.className = className;

    parent.appendChild(element);

    return element;
}


// Search books
async function loadBooks() {
    const container = document.getElementById("books-container");
    const message = document.getElementById("books-message");

    const params = new URLSearchParams({
        search: document.getElementById("search-input").value,
        genre: document.getElementById("genre").value,
        available: document.getElementById("available").checked
    });

    container.replaceChildren();
    message.textContent = "";

    try {
        const books = await request("/books?" + params);

        for (const book of books) {
            const card = document.createElement("article");
            card.className = "book-card";

            addText(card, "h3", book.title);
            addText(card, "p", book.authors.join(", "));
            addText(card, "p", book.genre);
            addText(card, "p", book.locations.join(", "));

            addText(card, "p",
                `${book.available_copies} of ${book.total_copies} copies available`,
                book.available_copies > 0
                    ? "available"
                    : "unavailable"
            );

            container.appendChild(card);
        }

        if (books.length === 0) {
            message.textContent = "No books found.";
        }

    } catch {
        message.textContent = "Unable to load books.";
    }
}


// Load genres
async function loadGenres() {
    try {
        const genres = await request("/genres");
        const select = document.getElementById("genre");

        for (const genre of genres) {
            select.add(new Option(genre, genre));
        }
    } catch {
        console.log("Unable to load genres.");
    }
}


// Search and filter events
document.getElementById("search-form").onsubmit = event => {
    event.preventDefault();
    loadBooks();
};

document.getElementById("genre").onchange = loadBooks;
document.getElementById("available").onchange = loadBooks;


// Check user session
async function checkSession() {
    let user = null;

    try {
        user = await request("/auth/me");
    } catch {
        user = null;
    }

    document.getElementById("username").textContent =
        user ? user.name : "";

    document.getElementById("login-btn").hidden = !!user;
    document.getElementById("signup-btn").hidden = !!user;
    document.getElementById("logout-btn").hidden = !user;

    return user;
}


// Login
document.getElementById("login-form").onsubmit = async event => {
    event.preventDefault();

    const data = Object.fromEntries(new FormData(event.target));
    const message = document.getElementById("login-message");

    try {
        await request("/auth/login", "POST", data);

        if (await checkSession()) {
            event.target.reset();
            message.textContent = "";
            showPage("home");
        } else {
            message.textContent = "Unable to establish session.";
        }

    } catch (error) {
        message.textContent = error.message === "HTTP 401"
            ? "Invalid email or password."
            : "Unable to log in.";
    }
};


// Sign Up
document.getElementById("signup-form").onsubmit = async event => {
    event.preventDefault();

    const data = Object.fromEntries(new FormData(event.target));

    try {
        await request("/auth/register", "POST", data);

        event.target.reset();
        showPage("login");

        document.getElementById("login-message").textContent =
            "Account created successfully.";

    } catch {
        document.getElementById("signup-message").textContent =
            "Unable to create account.";
    }
};


// Logout
document.getElementById("logout-btn").onclick = async () => {
    try {
        await request("/auth/logout", "POST");

        document.getElementById("loans-container").replaceChildren();

        await checkSession();
        showPage("home");

    } catch {
        alert("Unable to log out.");
    }
};


// Load personal loans
async function loadLoans() {
    const container = document.getElementById("loans-container");
    const message = document.getElementById("loans-message");

    container.replaceChildren();
    message.textContent = "";

    try {
        const loans = await request("/loans/me");

        for (const loan of loans) {
            const card = document.createElement("article");
            card.className = "loan-card";

            addText(card, "h3", loan.title);

            addText(card, "p",
                "Due: " + new Date(loan.return_date).toLocaleString()
            );

            if (loan.returned_at !== null) {
                addText(card, "p", "Returned", "available");
            } else {
                const timer = addText(card, "p", "", "countdown");
                timer.dataset.due = loan.return_date;
            }

            container.appendChild(card);
        }

        if (loans.length === 0) {
            message.textContent = "You have no loans.";
        }

        updateTimers();

    } catch (error) {
        message.textContent = error.message === "HTTP 401"
            ? "Please log in first."
            : "Unable to load loans.";
    }
}


// Calculate remaining time
function updateTimers() {
    document.querySelectorAll(".countdown").forEach(timer => {
        const remaining = new Date(timer.dataset.due) - Date.now();

        if (!Number.isFinite(remaining)) {
            timer.textContent = "Date unavailable";
            return;
        }

        if (remaining <= 0) {
            timer.textContent = "Overdue";
            timer.classList.add("overdue");
            return;
        }

        const days = Math.floor(remaining / 86400000);
        const hours = Math.floor(remaining / 3600000) % 24;
        const minutes = Math.floor(remaining / 60000) % 60;
        const seconds = Math.floor(remaining / 1000) % 60;

        timer.textContent =
            `${days}d ${hours}h ${minutes}m ${seconds}s`;
    });
}


// Initialize application
checkSession();
loadBooks();
loadGenres();

setInterval(updateTimers, 1000);