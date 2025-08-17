document.addEventListener("DOMContentLoaded", () => {
  const predictBtn = document.getElementById("predictBtn");
  const clearBtn = document.getElementById("clearBtn");
  const ticketText = document.getElementById("ticketText");
  const resultDiv = document.getElementById("result");
  const errorDiv = document.getElementById("error");
  const predLabel = document.getElementById("predLabel");
  const predConf = document.getElementById("predConf");
  const topList = document.getElementById("topList");

  predictBtn.addEventListener("click", async () => {
    const text = ticketText.value.trim();
    if (!text) return;

    try {
      const res = await fetch("/predict", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text })
      });

      const data = await res.json();

      if (data.error) {
        errorDiv.classList.remove("d-none");
        errorDiv.querySelector(".alert").textContent = data.error;
        resultDiv.classList.add("d-none");
        return;
      }

      // ✅ Fill in predictions
      predLabel.textContent = data.prediction;
      predConf.textContent = data.confidence + "%";

      // Clear old list
      topList.innerHTML = "";
      data.top.forEach(item => {
        const li = document.createElement("li");
        li.textContent = `${item.label} (${item.confidence}%)`;
        topList.appendChild(li);
      });

      // Show result, hide error
      resultDiv.classList.remove("d-none");
      errorDiv.classList.add("d-none");

    } catch (err) {
      errorDiv.classList.remove("d-none");
      errorDiv.querySelector(".alert").textContent = "Something went wrong!";
      resultDiv.classList.add("d-none");
    }
  });

  clearBtn.addEventListener("click", () => {
    ticketText.value = "";
    resultDiv.classList.add("d-none");
    errorDiv.classList.add("d-none");
  });
});
