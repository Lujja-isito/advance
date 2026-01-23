const timeValue = document.getElementById("timeValue");
const dateValue = document.getElementById("dateValue");
const timezoneValue = document.getElementById("timezoneValue");

const updateTime = async () => {
  if (!timeValue || !dateValue || !timezoneValue) {
    return;
  }

  try {
    const response = await fetch("/api/time");
    const data = await response.json();
    dateValue.textContent = data.date;
    timeValue.textContent = data.time;
    timezoneValue.textContent = data.timezone;
  } catch (error) {
    timeValue.textContent = "Offline";
    dateValue.textContent = "Offline";
    timezoneValue.textContent = "Offline";
  }
};

updateTime();
setInterval(updateTime, 30000);
