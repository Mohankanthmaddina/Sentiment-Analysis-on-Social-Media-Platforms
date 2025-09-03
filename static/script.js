window.onload = function () {
    fetch('/get_shorts')
      .then(res => res.json())
      .then(reels => renderReels(reels));
  };
  
  function renderReels(reels) {
    const container = document.getElementById("reelContainer");
    container.innerHTML = "";
  
    reels.forEach((video, index) => {
      const reelDiv = document.createElement("div");
      reelDiv.classList.add("reel");
  
      const iframe = video.includes("youtube.com")
        ? `<iframe src="${getEmbedUrl(video)}" class="video-frame" allowfullscreen></iframe>`
        : `<video src="${video}" class="video-frame" controls autoplay muted loop></video>`;
  
      reelDiv.innerHTML = `
        ${iframe}
        <div class="actions">
          <button onclick="sendFeedback('${video}', true, false, ${index})">👍 Like</button>
          <button onclick="sendFeedback('${video}', false, true, ${index})">👎 Dislike</button>
          <input type="text" id="comment-${index}" placeholder="Write a comment..." />
          <button onclick="sendFeedback('${video}', false, false, ${index})">💬 Comment</button>
        </div>
      `;
      container.appendChild(reelDiv);
    });
  }
  
  function getEmbedUrl(link) {
    let id = link.includes("shorts/")
      ? link.split("shorts/")[1]
      : new URL(link).searchParams.get("v");
    return `https://www.youtube.com/embed/${id}?autoplay=0&mute=1&playsinline=1`;
  }
  
  function sendFeedback(video, liked, disliked, index) {
    const comment = document.getElementById(`comment-${index}`).value;
    fetch("/submit_feedback", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ video, liked, disliked, comment })
    }).then(() => alert("Feedback submitted!"));
  }
  
  function showSentimentData() {
    fetch("/analyze_sentiment")
      .then(res => res.json())
      .then(data => {
        const div = document.getElementById("sentimentData");
        let html = "<h3>User Feedback</h3><table><tr><th>Video</th><th>Emotion</th><th>Comment</th><th>Like</th><th>Dislike</th><th>Sentiment</th></tr>";
        data.sentiment_data.forEach(row => {
          html += `<tr>
            <td>${row.short}</td>
            <td>${row.emotion}</td>
            <td>${row.comment}</td>
            <td>${row.liked}</td>
            <td>${row.disliked}</td>
            <td>${row.adjusted_sentiment}</td>
          </tr>`;
        });
        html += "</table>";
        data.plot_urls.forEach(url => {
          html += `<img src="${url}" class="sentiment-plot" alt="Sentiment Plot">`;
        });
        div.innerHTML = html;
      });
  }
  