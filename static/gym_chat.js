const chatBox = document.querySelector("#chat-box");
const questionInput = document.querySelector("#question-input");
const sendButton = document.querySelector("#send-btn");
const sampleButtons = document.querySelectorAll(".sample-btn");

function appendMessage(text, role) {
    const div = document.createElement("div");
    div.className = role === "user" ? "message user-msg" : "message bot-msg";
    div.textContent = text;
    chatBox.appendChild(div);
    chatBox.scrollTop = chatBox.scrollHeight;
    return div;
}

async function sendQuestion(customQuestion = null) {
    const question = (customQuestion ?? questionInput.value).trim();

    console.log("입력한 질문 : ", question);

    if (question === "") {
        appendMessage("질문을 입력하세요.", "bot");
        return;
    }

    appendMessage(question, "user");
    questionInput.value = "";
    questionInput.disabled = true;
    sendButton.disabled = true;

    const loadingMsg = appendMessage("서버에 질문을 보내는 중입니다.", "bot");

    const requestData = { question: question };
    console.log("전송할 JSON 데이터 :", requestData);

    try {
        const response = await fetch("/ask", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(requestData),
        });
        console.log("HTTP 상태 코드 : ", response.status);

        const responseData = await response.json();
        console.log("서버 응답 데이터 : ", responseData);

        if (!response.ok) {
            throw new Error(responseData.detail || "서버 요청에 실패했습니다.");
        }

        loadingMsg.textContent = responseData.answer || "응답을 받았습니다.";
    } catch (error) {
        console.error("요청 오류 : ", error);
        loadingMsg.textContent =
            error.message || "서버 연결 중 오류가 발생했습니다. 서버가 실행 중인지 확인해 주세요.";
    } finally {
        questionInput.disabled = false;
        sendButton.disabled = false;
        questionInput.focus();
        chatBox.scrollTop = chatBox.scrollHeight;
    }
}

if (sendButton) {
    sendButton.addEventListener("click", (event) => {
        event.preventDefault();
        sendQuestion();
    });
}

if (questionInput) {
    questionInput.addEventListener("keydown", function (event) {
        if (event.key === "Enter" && !event.isComposing) {
            event.preventDefault();
            sendQuestion();
        }
    });
}

sampleButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
        sendQuestion(btn.dataset.q);
    });
});
