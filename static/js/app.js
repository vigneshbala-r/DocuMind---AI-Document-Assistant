
// --------------------------------------------------
// DOM ELEMENTS
// --------------------------------------------------

const fileInput = document.getElementById("fileInput");
const browseBtn = document.getElementById("browseBtn");
const uploadArea = document.getElementById("uploadArea");
const uploadStatus = document.getElementById("uploadStatus");

const documentName = document.getElementById("documentName");
const documentMeta = document.getElementById("documentMeta");
const documentCard = document.getElementById("documentCard");
const removeDocumentBtn = document.getElementById("removeDocumentBtn");

const chatMessages = document.getElementById("chatMessages");
const chatForm = document.getElementById("chatForm");
const questionInput = document.getElementById("questionInput");
const sendBtn = document.getElementById("sendBtn");

const chatStatus = document.getElementById("chatStatus");
const clearChatBtn = document.getElementById("clearChatBtn");
const newChatBtn = document.getElementById("newChatBtn");
const conversationList = document.getElementById("conversationList");


// --------------------------------------------------
// APPLICATION STATE
// --------------------------------------------------

let documentUploaded = false;
let currentDocumentId = null;

let currentConversationId = null;
let currentConversation = null;
let conversations = [];

let isUploading = false;
let isSending = false;
let isDeleting = false;
let isSwitchingConversation = false;


// --------------------------------------------------
// UPLOAD AREA
// --------------------------------------------------

browseBtn.addEventListener("click", () => {
    fileInput.click();
});

fileInput.addEventListener("change", () => {
    if (fileInput.files.length > 0) {
        uploadDocument(fileInput.files[0]);
    }
});

uploadArea.addEventListener("dragover", (event) => {
    event.preventDefault();
    uploadArea.classList.add("dragging");
});

uploadArea.addEventListener("dragleave", () => {
    uploadArea.classList.remove("dragging");
});

uploadArea.addEventListener("drop", (event) => {
    event.preventDefault();
    uploadArea.classList.remove("dragging");

    const file = event.dataTransfer.files[0];

    if (file) {
        uploadDocument(file);
    }
});


// --------------------------------------------------
// UPLOAD DOCUMENT
// --------------------------------------------------

async function uploadDocument(file) {
    if (isUploading || isDeleting || isSending) return;

    if (
        file.type !== "application/pdf" &&
        !file.name.toLowerCase().endsWith(".pdf")
    ) {
        showUploadStatus("Please upload a PDF file.", "error");
        return;
    }

    if (file.size > 20 * 1024 * 1024) {
        showUploadStatus("File size must be below 20 MB.", "error");
        return;
    }

    const formData = new FormData();
    formData.append("file", file);

    isUploading = true;

    browseBtn.disabled = true;
    removeDocumentBtn.disabled = true;
    browseBtn.textContent = "Processing...";

    showUploadStatus(
        "Uploading PDF and generating embeddings. Please wait...",
        "loading"
    );

    try {
        const response = await fetch("/api/upload", {
            method: "POST",
            body: formData
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.error || "Document upload failed.");
        }

        documentUploaded = true;
        currentDocumentId = data.document.document_id;

        updateDocument(data.document);

        // A new PDF starts a separate conversation.
        await createNewConversation();

        showUploadStatus(
            "Document uploaded and processed successfully!",
            "success"
        );

    } catch (error) {
        showUploadStatus(error.message, "error");

    } finally {
        isUploading = false;

        browseBtn.disabled = false;
        browseBtn.textContent = "Browse Files";

        fileInput.value = "";

        removeDocumentBtn.disabled = false;
        updateChatControls();
    }
}


// --------------------------------------------------
// UPLOAD STATUS
// --------------------------------------------------

function showUploadStatus(message, type) {
    uploadStatus.textContent = message;
    uploadStatus.className = "upload-status " + type;
}


// --------------------------------------------------
// UPDATE DOCUMENT INFORMATION
// --------------------------------------------------

function updateDocument(document) {
    documentName.textContent = document.filename;

    documentMeta.textContent =
        `${document.page_count} page(s) · ${document.chunk_count} chunks`;

    documentCard.classList.remove("empty-document");
    removeDocumentBtn.hidden = false;
}


// --------------------------------------------------
// RESET DOCUMENT UI
// --------------------------------------------------

function resetDocumentUI() {
    documentUploaded = false;
    currentDocumentId = null;

    documentName.textContent = "No document uploaded";
    documentMeta.textContent = "Upload a PDF to get started";

    documentCard.classList.add("empty-document");

    removeDocumentBtn.hidden = true;
    removeDocumentBtn.disabled = false;

    questionInput.value = "";
    questionInput.style.height = "auto";

    updateChatControls();
}


// --------------------------------------------------
// REMOVE DOCUMENT
// --------------------------------------------------

removeDocumentBtn.addEventListener("click", removeDocument);

async function removeDocument() {
    if (isDeleting || isUploading || isSending) return;

    const confirmed = window.confirm(
        "Are you sure you want to remove this document? " +
        "Its uploaded PDF and FAISS data will be deleted. " +
        "Saved conversations will remain in your chat history."
    );

    if (!confirmed) return;

    isDeleting = true;

    removeDocumentBtn.disabled = true;
    browseBtn.disabled = true;

    showUploadStatus("Removing document. Please wait...", "loading");

    try {
        const response = await fetch("/api/document", {
            method: "DELETE"
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.error || "Unable to remove document.");
        }

        resetDocumentUI();

        showUploadStatus(
            "Document removed. Your saved chat history is still available.",
            "success"
        );

    } catch (error) {
        showUploadStatus(error.message, "error");

    } finally {
        isDeleting = false;

        removeDocumentBtn.disabled = false;
        browseBtn.disabled = false;

        updateChatControls();
    }
}


// --------------------------------------------------
// LOAD EXISTING DOCUMENT STATUS
// --------------------------------------------------

async function loadDocumentStatus() {
    try {
        const response = await fetch("/api/document");
        const data = await response.json();

        if (data.success && data.document) {
            documentUploaded = true;
            currentDocumentId = data.document.document_id;

            updateDocument(data.document);

        } else {
            resetDocumentUI();
        }

    } catch (error) {
        console.error("Unable to load document status:", error);
    }
}


// --------------------------------------------------
// CREATE NEW CONVERSATION
// --------------------------------------------------

async function createNewConversation() {
    try {
        const response = await fetch("/api/conversations", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({})
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.error || "Unable to create a new chat.");
        }

        currentConversationId = data.conversation_id;

        await loadConversations();

        // Show the newly created conversation.
        const newConversation = conversations.find(
            item => item.id === currentConversationId
        );

        currentConversation = newConversation || {
            id: currentConversationId,
            title: "New Chat",
            document_id: currentDocumentId,
            document_name: documentName.textContent
        };

        clearChatMessages();
        updateChatControls();
        renderConversationList();

        return true;

    } catch (error) {
        console.error("CREATE CHAT ERROR:", error);

        chatStatus.textContent = error.message;
        return false;
    }
}


// --------------------------------------------------
// LOAD ALL CONVERSATIONS
// --------------------------------------------------

async function loadConversations() {
    try {
        const response = await fetch("/api/conversations");
        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.error || "Unable to load chat history.");
        }

        conversations = data.conversations || [];

        renderConversationList();

    } catch (error) {
        console.error("LOAD HISTORY ERROR:", error);

        conversationList.innerHTML = "";

        const message = document.createElement("p");
        message.className = "history-empty";
        message.textContent = "Unable to load conversations.";

        conversationList.appendChild(message);
    }
}


// --------------------------------------------------
// DISPLAY CONVERSATION LIST
// --------------------------------------------------

function renderConversationList() {
    conversationList.innerHTML = "";

    if (conversations.length === 0) {
        const emptyMessage = document.createElement("p");

        emptyMessage.className = "history-empty";
        emptyMessage.textContent = "No conversations yet.";

        conversationList.appendChild(emptyMessage);
        return;
    }

    conversations.forEach((conversation) => {
        const item = document.createElement("div");

        item.className = "conversation-item";

        if (conversation.id === currentConversationId) {
            item.classList.add("active");
        }

        const selectButton = document.createElement("button");

        selectButton.type = "button";
        selectButton.className = "conversation-select";

        const title = document.createElement("span");
        title.className = "conversation-title";
        title.textContent = conversation.title || "New Chat";

        const documentLabel = document.createElement("span");
        documentLabel.className = "conversation-document";
        documentLabel.textContent =
            conversation.document_name || "No PDF attached";

        selectButton.appendChild(title);
        selectButton.appendChild(documentLabel);

        selectButton.addEventListener("click", () => {
            openConversation(conversation.id);
        });

        item.appendChild(selectButton);

        conversationList.appendChild(item);
    });
}


// --------------------------------------------------
// OPEN A SAVED CONVERSATION
// --------------------------------------------------

async function openConversation(conversationId) {
    if (isSending || isUploading || isDeleting || isSwitchingConversation) {
        return;
    }

    isSwitchingConversation = true;

    try {
        const response = await fetch(
            `/api/conversations/${encodeURIComponent(conversationId)}`
        );

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.error || "Unable to open conversation.");
        }

        currentConversationId = data.conversation.id;
        currentConversation = data.conversation;

        clearChatMessages();

        (data.messages || []).forEach((message) => {
            addMessage(
                message.role,
                message.content,
                message.sources || []
            );
        });

        renderConversationList();
        updateChatControls();

        if (!data.messages || data.messages.length === 0) {
            showWelcomeMessage();
        }

    } catch (error) {
        console.error("OPEN CONVERSATION ERROR:", error);
        chatStatus.textContent = error.message;

    } finally {
        isSwitchingConversation = false;
        updateChatControls();
    }
}


// --------------------------------------------------
// CHECK WHETHER SELECTED CHAT MATCHES ACTIVE PDF
// --------------------------------------------------

function conversationMatchesActiveDocument() {
    if (!documentUploaded || !currentDocumentId) {
        return false;
    }

    if (!currentConversation) {
        return false;
    }

    return currentConversation.document_id === currentDocumentId;
}


// --------------------------------------------------
// UPDATE CHAT INPUT STATE
// --------------------------------------------------

function updateChatControls() {
    const canChat =
        documentUploaded &&
        currentConversation &&
        conversationMatchesActiveDocument() &&
        !isSending &&
        !isUploading &&
        !isDeleting &&
        !isSwitchingConversation;

    questionInput.disabled = !canChat;
    sendBtn.disabled = !canChat;

    if (!currentConversation) {
        chatStatus.textContent =
            "Start a new chat to begin.";

    } else if (!documentUploaded) {
        chatStatus.textContent =
            currentConversation.document_name
                ? `Saved conversation · ${currentConversation.document_name}. This is saved history. Start a new chat to use your current PDF.`
                : "Upload a PDF to start chatting.";

    } else if (!conversationMatchesActiveDocument()) {
        chatStatus.textContent =
            `This conversation belongs to ${currentConversation.document_name || "another PDF"}. This is saved history. Start a new chat to use your current PDF.`;

    } else {
        chatStatus.textContent =
            `Chatting with ${currentConversation.document_name || "your document"}`;
    }
}


// --------------------------------------------------
// CHAT FORM
// --------------------------------------------------

chatForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const question = questionInput.value.trim();

    if (!question || isSending || isUploading || isDeleting) {
        return;
    }

    if (!documentUploaded) {
        addMessage(
            "assistant",
            "Please upload a PDF before asking questions."
        );
        return;
    }

    if (!currentConversation) {
        const created = await createNewConversation();

        if (!created) return;
    }

    if (!conversationMatchesActiveDocument()) {
        addMessage(
            "assistant",
            "This conversation belongs to a different PDF. " +
            "Please upload its original PDF or start a new chat."
        );
        return;
    }

    questionInput.value = "";
    questionInput.style.height = "auto";

    addMessage("user", question);

    await sendQuestion(question);
});


// --------------------------------------------------
// SEND QUESTION TO FLASK
// --------------------------------------------------

async function sendQuestion(question) {
    isSending = true;

    updateChatControls();

    browseBtn.disabled = true;
    removeDocumentBtn.disabled = true;

    const loadingElement = addLoadingMessage();

    try {
        const response = await fetch("/api/chat", {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                question: question,
                conversation_id: currentConversationId
            })
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.error || "Unable to generate answer.");
        }

        currentConversationId = data.conversation_id;

        loadingElement.remove();

        addMessage(
            "assistant",
            data.answer,
            data.sources
        );

        // Refresh titles and ordering in the sidebar.
        await loadConversations();

        currentConversation = conversations.find(
            item => item.id === currentConversationId
        ) || currentConversation;

        renderConversationList();

    } catch (error) {
        loadingElement.remove();

        addMessage(
            "assistant",
            "Error: " + error.message
        );

    } finally {
        isSending = false;

        browseBtn.disabled = false;
        removeDocumentBtn.disabled = false;

        updateChatControls();
        questionInput.focus();
    }
}


// --------------------------------------------------
// MARKDOWN: ESCAPE HTML SAFELY
// --------------------------------------------------

function escapeHTML(text) {
    return String(text)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}


// --------------------------------------------------
// MARKDOWN: INLINE FORMATTING
// --------------------------------------------------

function renderInlineMarkdown(text) {
    let safeText = escapeHTML(text);

    const codeBlocks = [];

    safeText = safeText.replace(/`([^`]+)`/g, (match, code) => {
        const placeholder = `%%INLINECODE${codeBlocks.length}%%`;

        codeBlocks.push(`<code>${code}</code>`);

        return placeholder;
    });

    safeText = safeText.replace(
        /\*\*(.+?)\*\*/g,
        "<strong>$1</strong>"
    );

    safeText = safeText.replace(
        /__(.+?)__/g,
        "<strong>$1</strong>"
    );

    safeText = safeText.replace(
        /(^|[^*])\*([^*\n]+)\*(?!\*)/g,
        "$1<em>$2</em>"
    );

    safeText = safeText.replace(
        /(^|[^_])_([^_\n]+)_(?!_)/g,
        "$1<em>$2</em>"
    );

    codeBlocks.forEach((code, index) => {
        safeText = safeText.replace(
            `%%INLINECODE${index}%%`,
            code
        );
    });

    return safeText;
}


// --------------------------------------------------
// MARKDOWN: FULL MESSAGE RENDERER
// --------------------------------------------------

function renderMarkdown(content) {
    const lines = String(content ?? "")
        .replace(/\r\n/g, "\n")
        .split("\n");

    let html = "";
    let paragraphLines = [];
    let listType = null;
    let codeLines = [];
    let insideCodeBlock = false;

    function flushParagraph() {
        if (paragraphLines.length > 0) {
            html += `<p>${paragraphLines.map(renderInlineMarkdown).join("<br>")}</p>`;
            paragraphLines = [];
        }
    }

    function closeList() {
        if (listType) {
            html += listType === "ordered" ? "</ol>" : "</ul>";
            listType = null;
        }
    }

    function flushCodeBlock() {
        html += `<pre><code>${escapeHTML(codeLines.join("\n"))}</code></pre>`;
        codeLines = [];
    }

    for (const line of lines) {
        const trimmed = line.trim();

        if (trimmed.startsWith("```")) {
            flushParagraph();
            closeList();

            if (insideCodeBlock) {
                flushCodeBlock();
                insideCodeBlock = false;
            } else {
                insideCodeBlock = true;
            }

            continue;
        }

        if (insideCodeBlock) {
            codeLines.push(line);
            continue;
        }

        if (!trimmed) {
            flushParagraph();
            closeList();
            continue;
        }

        const headingMatch = trimmed.match(/^(#{1,6})\s+(.+)$/);

        if (headingMatch) {
            flushParagraph();
            closeList();

            const level = headingMatch[1].length;

            html += `<h${level}>${renderInlineMarkdown(headingMatch[2])}</h${level}>`;
            continue;
        }

        if (/^(-{3,}|\*{3,}|_{3,})$/.test(trimmed)) {
            flushParagraph();
            closeList();

            html += "<hr>";
            continue;
        }

        const unorderedMatch = trimmed.match(/^[-*+]\s+(.+)$/);

        if (unorderedMatch) {
            flushParagraph();

            if (listType !== "unordered") {
                closeList();
                html += "<ul>";
                listType = "unordered";
            }

            html += `<li>${renderInlineMarkdown(unorderedMatch[1])}</li>`;
            continue;
        }

        const orderedMatch = trimmed.match(/^\d+[.)]\s+(.+)$/);

        if (orderedMatch) {
            flushParagraph();

            if (listType !== "ordered") {
                closeList();
                html += "<ol>";
                listType = "ordered";
            }

            html += `<li>${renderInlineMarkdown(orderedMatch[1])}</li>`;
            continue;
        }

        const quoteMatch = trimmed.match(/^>\s?(.*)$/);

        if (quoteMatch) {
            flushParagraph();
            closeList();

            html += `<blockquote>${renderInlineMarkdown(quoteMatch[1])}</blockquote>`;
            continue;
        }

        closeList();
        paragraphLines.push(trimmed);
    }

    flushParagraph();
    closeList();

    if (insideCodeBlock) {
        flushCodeBlock();
    }

    return html;
}


// --------------------------------------------------
// ADD CHAT MESSAGE
// --------------------------------------------------

function addMessage(role, content, sources = []) {
    const currentWelcome =
        chatMessages.querySelector(".welcome-message");

    if (currentWelcome) {
        currentWelcome.remove();
    }

    const message = document.createElement("div");
    message.className = `message ${role}`;

    const avatar = document.createElement("div");
    avatar.className = "message-avatar";
    avatar.textContent = role === "user" ? "U" : "AI";

    const messageContent = document.createElement("div");
    messageContent.className = "message-content";

    if (role === "assistant") {
        const markdownBody = document.createElement("div");

        markdownBody.className = "markdown-body";
        markdownBody.innerHTML = renderMarkdown(content);

        messageContent.appendChild(markdownBody);

    } else {
        const paragraph = document.createElement("p");

        paragraph.textContent = content;
        messageContent.appendChild(paragraph);
    }

    if (
        role === "assistant" &&
        Array.isArray(sources) &&
        sources.length > 0
    ) {
        const sourcesContainer = document.createElement("div");
        sourcesContainer.className = "sources";

        const heading = document.createElement("h4");
        heading.textContent = "Sources";

        sourcesContainer.appendChild(heading);

        sources.forEach((source) => {
            const sourceItem = document.createElement("span");

            sourceItem.className = "source-item";
            sourceItem.textContent =
                `Page ${source.page_number} · ${source.chunk_id}`;

            sourcesContainer.appendChild(sourceItem);
        });

        messageContent.appendChild(sourcesContainer);
    }

    message.appendChild(avatar);
    message.appendChild(messageContent);

    chatMessages.appendChild(message);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}


// --------------------------------------------------
// LOADING INDICATOR
// --------------------------------------------------

function addLoadingMessage() {
    const currentWelcome =
        chatMessages.querySelector(".welcome-message");

    if (currentWelcome) {
        currentWelcome.remove();
    }

    const loading = document.createElement("div");

    loading.className = "loading-message";
    loading.textContent =
        "AI is searching your document and generating an answer...";

    chatMessages.appendChild(loading);
    chatMessages.scrollTop = chatMessages.scrollHeight;

    return loading;
}


// --------------------------------------------------
// WELCOME MESSAGE
// --------------------------------------------------

function showWelcomeMessage() {
    const welcome = document.createElement("div");

    welcome.className = "welcome-message";

    const icon = document.createElement("div");
    icon.className = "welcome-icon";
    icon.textContent = "✦";

    const heading = document.createElement("h2");
    heading.textContent = "What would you like to know?";

    const description = document.createElement("p");
    description.textContent =
        "Ask questions about your uploaded PDF. I'll find relevant information and explain it.";

    const suggestions = document.createElement("div");
    suggestions.className = "suggestion-list";

    [
        "Summarize this document",
        "What are the main topics?",
        "What important information does it contain?"
    ].forEach((text) => {
        const button = document.createElement("button");

        button.type = "button";
        button.className = "suggestion";
        button.textContent = text;

        suggestions.appendChild(button);
    });

    welcome.appendChild(icon);
    welcome.appendChild(heading);
    welcome.appendChild(description);
    welcome.appendChild(suggestions);

    chatMessages.appendChild(welcome);
}


// --------------------------------------------------
// CLEAR VISIBLE CHAT MESSAGES
// --------------------------------------------------

function clearChatMessages() {
    chatMessages.innerHTML = "";
    showWelcomeMessage();
}


// --------------------------------------------------
// NEW CHAT BUTTONS
// --------------------------------------------------

newChatBtn.addEventListener("click", async () => {
    if (isSending || isUploading || isDeleting) return;

    await createNewConversation();
});

clearChatBtn.addEventListener("click", async () => {
    if (isSending || isUploading || isDeleting) return;

    await createNewConversation();
});


// --------------------------------------------------
// SUGGESTED QUESTIONS
// --------------------------------------------------

chatMessages.addEventListener("click", (event) => {
    const suggestion = event.target.closest(".suggestion");

    if (!suggestion) return;

    if (!documentUploaded) {
        showUploadStatus(
            "Upload a PDF before asking questions.",
            "error"
        );
        return;
    }

    questionInput.value = suggestion.textContent.trim();
    chatForm.requestSubmit();
});


// --------------------------------------------------
// TEXTAREA AUTO RESIZE
// --------------------------------------------------

questionInput.addEventListener("input", () => {
    questionInput.style.height = "auto";

    questionInput.style.height =
        Math.min(questionInput.scrollHeight, 120) + "px";
});


// --------------------------------------------------
// ENTER TO SEND
// SHIFT + ENTER FOR NEW LINE
// --------------------------------------------------

questionInput.addEventListener("keydown", (event) => {
    if (
        event.key === "Enter" &&
        !event.shiftKey &&
        !event.isComposing
    ) {
        event.preventDefault();
        chatForm.requestSubmit();
    }
});


// --------------------------------------------------
// INITIALIZE APPLICATION
// --------------------------------------------------

async function initializeApplication() {
    await loadDocumentStatus();
    await loadConversations();

    if (conversations.length > 0) {
        // Restore the most recently updated conversation.
        await openConversation(conversations[0].id);
    } else {
        await createNewConversation();
    }

    updateChatControls();
}

initializeApplication();
