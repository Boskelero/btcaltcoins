// Fixing all the publish date to be converted to Hours and Days. ( Example: 10 days ago by)
function timeAgo() {
    const timeElements = document.querySelectorAll('.convert-time-hours');

    timeElements.forEach(element => {
        const utcTimeString = element.getAttribute('data-time');
        const utcTime = new Date(utcTimeString);
        const now = new Date();

        const timeDifference = Math.floor((now - utcTime) / 1000);
        let timeAgoText;

        if (timeDifference < 60) {
            timeAgoText = `${timeDifference} Seconds ago`;
        } else if (timeDifference < 3600) {
            const minutes = Math.floor(timeDifference / 60);
            timeAgoText = `${minutes} ${minutes === 1 ? 'Minute' : 'Minutes'} ago`;
        } else if (timeDifference < 86400) {
            const hours = Math.floor(timeDifference / 3600);
            timeAgoText = `${hours} ${hours === 1 ? 'Hour' : 'Hours'} ago`;
        } else {
            const days = Math.floor(timeDifference / 86400);
            timeAgoText = `${days} ${days === 1 ? 'Day' : 'Days'} ago`;
        }

        element.textContent = timeAgoText;
    });
}

// Run timeAgo() when the page loads
document.addEventListener('DOMContentLoaded', timeAgo);

// If the user clicks on Load more button to see new articles we recall this JS function
// Listen for HTMX content updates and re-run timeAgo()
document.addEventListener('htmx:afterSettle', function () {
    timeAgo();  // Re-run function when new content is added
});

timeAgo();