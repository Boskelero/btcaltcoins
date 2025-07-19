
// function setCookieTimer(key, hours) {
//     const timestamp = new Date().getTime() + hours * 60 * 60 * 1000;
//     try {
//         localStorage.setItem(key, timestamp);
//     } catch (e) {
//         // fallback to cookie
//         const d = new Date();
//         d.setTime(timestamp);
//         document.cookie = `${key}=1;expires=${d.toUTCString()};path=/`;
//     }
// }

// function hasExpired(key) {
//     try {
//         const value = localStorage.getItem(key);
//         if (!value) return true;
//         return parseInt(value) < new Date().getTime();
//     } catch (e) {
//         // fallback check with cookies
//         const cookies = document.cookie.split(";");
//         for (let c of cookies) {
//             if (c.trim().startsWith(`${key}=`)) return false;
//         }
//         return true;
//     }
// }

// document.addEventListener("DOMContentLoaded", function () {
//     const banner = document.getElementById("cookie_container");

//     if (hasExpired("Cryptonic-cookie")) {
//         banner.style.display = "block";

//         document.getElementById("acceptCookies").onclick = function () {
//             setCookieTimer("Cryptonic-cookie", 12);
//             banner.style.display = "none";
//         };

//         document.getElementById("declineCookies").onclick = function () {
//             setCookieTimer("Cryptonic-cookie", 12);
//             banner.style.display = "none";
//         };
//     }
// });

