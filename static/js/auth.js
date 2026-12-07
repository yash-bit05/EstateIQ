// ---------------- REGISTER FUNCTION ----------------

const registerForm = document.getElementById("registerForm");

if (registerForm) {

    registerForm.addEventListener("submit", async function (event) {

        event.preventDefault();

        const first_name = document.getElementById("first_name").value.trim();
        const last_name = document.getElementById("last_name").value.trim();
        const mobile = document.getElementById("mobile").value.trim();
        const email = document.getElementById("email").value.trim();
        const password = document.getElementById("password").value;
        const confirm_password = document.getElementById("confirm_password").value;

        const message = document.getElementById("message");
        const button = document.getElementById("registerButton");

        message.style.color = "red";

        // Password matching

        if (password !== confirm_password) {
            message.innerText = "Passwords do not match!";
            return;
        }

        if (password.length < 8) {
            message.innerText = "Password must contain at least 8 characters!";
            return;
        }

        button.disabled = true;
        button.innerText = "Creating Account...";

        try {

            const response = await fetch("/user/register", {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    first_name: first_name,
                    last_name: last_name,
                    mobile: mobile,
                    email: email,
                    password: password
                })

            });

            const result = await response.json();

            if (response.ok) {

                message.style.color = "green";
                message.innerText = "Registration successful! Redirecting to login...";

                registerForm.reset();

                setTimeout(function () {
                    window.location.href = "/login";
                }, 1500);

            } else {

                message.style.color = "red";
                message.innerText = result.detail || "Registration failed!";

            }

        }

        catch (error) {

            message.style.color = "red";
            message.innerText = "Unable to connect to server.";

        }

        finally {

            button.disabled = false;
            button.innerText = "Create Account";

        }

    });

}

// ---------------- LOGIN FUNCTION ----------------

const loginForm = document.getElementById("loginForm");

if (loginForm) {

    loginForm.addEventListener("submit", async function (event) {

        event.preventDefault();

        const email = document.getElementById("email").value.trim();
        const password = document.getElementById("password").value;

        const message = document.getElementById("loginMessage");
        const button = document.getElementById("loginButton");

        button.disabled = true;
        button.innerText = "Logging in...";

        message.innerText = "";

        try {

            const response = await fetch("/user/login", {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    email: email,
                    password: password
                })

            });

            const result = await response.json();

            if (response.ok) {

                // Save Login Information

                localStorage.setItem(
                    "access_token",
                    result.access_token
                );

                localStorage.setItem(
                    "user",
                    JSON.stringify(result.user)
                );

                message.style.color = "green";
                message.innerText = "Login successful! Redirecting...";

                setTimeout(function () {

                    window.location.href = "/";

                }, 1200);

            } else {

                message.style.color = "red";
                message.innerText = result.detail || "Invalid email or password.";

            }

        }

        catch (error) {

            message.style.color = "red";
            message.innerText = "Unable to connect to server.";

        }

        finally {

            button.disabled = false;
            button.innerText = "Login";

        }

    });

}

// ---------------- FORGOT PASSWORD ----------------

const forgotForm = document.getElementById("forgotForm");

if (forgotForm) {

    forgotForm.addEventListener("submit", async function(event) {

        event.preventDefault();

        const email = document.getElementById("forgotEmail").value.trim();

        const message = document.getElementById("forgotMessage");
        const button = document.getElementById("forgotButton");

        button.disabled = true;
        button.innerText = "Generating...";

        try {

            const response = await fetch("/user/forgot-password", {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({ email: email })

            });

            const result = await response.json();

            if (response.ok) {

                message.style.color = "green";

                message.innerHTML =
                    "Reset link generated successfully!<br>" +
                    `<a href="${result.reset_link}">Open Reset Link</a>`;

            } else {

                message.style.color = "red";
                message.innerText = result.detail || "Something went wrong.";

            }

        }

        catch (error) {

            message.style.color = "red";
            message.innerText = "Unable to connect to server.";

        }

        finally {

            button.disabled = false;
            button.innerText = "Generate Reset Link";

        }

    });

}

// ---------------- RESET PASSWORD ----------------

const resetForm = document.getElementById("resetForm");

if (resetForm) {

    resetForm.addEventListener("submit", async function(event) {

        event.preventDefault();

        const password = document.getElementById("newPassword").value;
        const confirmPassword = document.getElementById("confirmNewPassword").value;

        const message = document.getElementById("resetMessage");
        const button = document.getElementById("resetButton");

        if (password !== confirmPassword) {
            message.style.color = "red";
            message.innerText = "Passwords do not match!";
            return;
        }

        const token = window.location.pathname.split("/").pop();

        button.disabled = true;
        button.innerText = "Updating...";

        try {

            const response = await fetch(
                `/user/reset-password/${encodeURIComponent(token)}`,
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({
                        new_password: password
                    })
                }
            );

            const result = await response.json();

            if (response.ok) {

                message.style.color = "green";
                message.innerText = "Password reset successfully! Redirecting...";

                resetForm.reset();

                setTimeout(function() {
                    window.location.href = "/login";
                }, 1500);

            } else {

                message.style.color = "red";
                message.innerText = result.detail || "Password reset failed.";

            }

        } catch (error) {

            message.style.color = "red";
            message.innerText = "Unable to connect to server.";

        } finally {

            button.disabled = false;
            button.innerText = "Reset Password";

        }

    });

}