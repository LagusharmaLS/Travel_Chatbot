document.addEventListener('DOMContentLoaded', () => {
    // DOM Elements
    const sidebar = document.getElementById('sidebar');
    const toggleSidebarBtn = document.getElementById('toggle-sidebar-btn');
    const newChatBtn = document.getElementById('new-chat-btn');
    const chatBody = document.getElementById('chat-body');
    const chatInput = document.getElementById('chat-input');
    const sendBtn = document.getElementById('send-btn');
    const voiceBtn = document.getElementById('voice-btn');
    const downloadBtn = document.getElementById('download-btn');
    const historyToday = document.getElementById('history-today');
    const historyYesterday = document.getElementById('history-yesterday');
    const historyPrevious = document.getElementById('history-previous');
    const profileBtn = document.getElementById('profile-btn');
    const logoutBtn = document.getElementById('logout-btn');
    const loginBtn = document.getElementById('login-btn');
    const signupBtn = document.getElementById('signup-btn');
    const profileNameDisplay = document.getElementById('profile-name-display');
    const profileImg = document.getElementById('profile-img');
    const authPopup = document.getElementById('auth-popup');
    const popupTitle = document.getElementById('popup-title');
    const authUsername = document.getElementById('auth-username');
    const authEmail = document.getElementById('auth-email');
    const authPassword = document.getElementById('auth-password');
    const authSubmitBtn = document.getElementById('auth-submit-btn');
    const closeAuthPopupBtn = document.getElementById('close-auth-popup-btn');
    const appleAuthBtn = document.getElementById('apple-auth-btn');
    const googleAuthBtn = document.getElementById('google-auth-btn');
    const githubAuthBtn = document.getElementById('github-auth-btn');
    const profilePopup = document.getElementById('profile-popup');
    const closeProfilePopupBtn = document.getElementById('close-profile-popup-btn');
    const profilePicture = document.getElementById('profile-picture');
    const profileName = document.getElementById('profile-name');
    const profileEmail = document.getElementById('profile-email');
    const profileSaveBtn = document.getElementById('profile-save-btn');
    const themeBtn = document.getElementById('theme-btn');
    const themePopup = document.getElementById('theme-popup');
    const closeThemePopupBtn = document.getElementById('close-theme-popup-btn');
    const themeLightBtn = document.getElementById('theme-light-btn');
    const themeDarkBtn = document.getElementById('theme-dark-btn');
    const themeSriLankaBtn = document.getElementById('theme-sri-lanka-btn');
    const fileUpload = document.getElementById('file-upload');
    const uploadBtn = document.getElementById('upload-btn');

    // State Variables
    let currentChat = { id: null, name: 'New Chat', messages: [], timestamp: new Date().toISOString() };
    let chatHistory = JSON.parse(localStorage.getItem('chatHistory')) || [];
    let profile = { name: 'Guest', email: '', picture: '' };
    let isLoggedIn = false;
    let recognition = null;
    let isRecording = false;

    // Initialize
    loadTheme();
    checkLoginStatus();
    if (currentChat.messages.length === 0) {
        displayWelcomeMessage();
    }
    renderChatHistory();

    // Event Listeners
    toggleSidebarBtn.addEventListener('click', toggleSidebar);
    newChatBtn.addEventListener('click', startNewChat);
    sendBtn.addEventListener('click', sendMessage);
    chatInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
    voiceBtn.addEventListener('click', toggleVoiceInput);
    downloadBtn.addEventListener('click', downloadChat);
    loginBtn.addEventListener('click', () => showAuthPopup('Login'));
    signupBtn.addEventListener('click', () => showAuthPopup('Signup'));
    authSubmitBtn.addEventListener('click', handleAuth);
    closeAuthPopupBtn.addEventListener('click', () => closePopup(authPopup));
    appleAuthBtn.addEventListener('click', () => handleSocialAuth('Apple'));
    googleAuthBtn.addEventListener('click', () => handleSocialAuth('Google'));
    githubAuthBtn.addEventListener('click', () => handleSocialAuth('GitHub'));
    logoutBtn.addEventListener('click', handleLogout);
    profileBtn.addEventListener('click', showProfilePopup);
    closeProfilePopupBtn.addEventListener('click', () => closePopup(profilePopup));
    profilePicture.addEventListener('change', handleProfilePictureUpload);
    profileSaveBtn.addEventListener('click', saveProfile);
    themeBtn.addEventListener('click', showThemePopup);
    closeThemePopupBtn.addEventListener('click', () => closePopup(themePopup));
    themeLightBtn.addEventListener('click', () => setTheme('light'));
    themeDarkBtn.addEventListener('click', () => setTheme('dark'));
    themeSriLankaBtn.addEventListener('click', () => setTheme('sri-lanka'));
    uploadBtn.addEventListener('click', () => fileUpload.click());
    fileUpload.addEventListener('change', handleFileUpload);

    // Helper Functions
    function closeAllPopups() {
        [authPopup, profilePopup, themePopup].forEach(popup => popup.classList.remove('active'));
    }

    function showPopup(popup) {
        closeAllPopups();
        popup.classList.add('active');
    }

    function closePopup(popup) {
        popup.classList.remove('active');
    }

    function showAuthPopup(type) {
        popupTitle.textContent = type;
        showPopup(authPopup);
        authUsername.value = '';
        authEmail.value = '';
        authPassword.value = '';
    }

    function showProfilePopup() {
        showPopup(profilePopup);
        loadProfile();
    }

    function showThemePopup() {
        showPopup(themePopup);
    }

    function validateEmail(email) {
        return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
    }

    // Authentication Functions
    async function checkLoginStatus() {
        try {
            const response = await fetch('/profile');
            if (response.ok) {
                profile = await response.json();
                isLoggedIn = true;
                await syncLocalWithServer();
            } else {
                isLoggedIn = false;
                profile = { name: 'Guest', email: '', picture: '' };
            }
            updateProfileDisplay();
            renderChatHistory();
        } catch (error) {
            console.error('Error checking login status:', error);
            isLoggedIn = false;
            updateProfileDisplay();
            renderChatHistory();
        }
    }

    async function handleAuth() {
        const username = authUsername.value.trim();
        const email = authEmail.value.trim();
        const password = authPassword.value.trim();
        const type = popupTitle.textContent.toLowerCase();

        if (!username || !email || !password) {
            alert('Please fill out all fields.');
            return;
        }

        if (!validateEmail(email)) {
            alert('Please enter a valid email address.');
            return;
        }

        try {
            const response = await fetch('/auth', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username, email, password, type })
            });
            const data = await response.json();
            if (response.ok) {
                isLoggedIn = true;
                profile.name = username;
                profile.email = email;
                closePopup(authPopup);
                updateProfileDisplay();
                await syncLocalWithServer();
                renderChatHistory();
            } else {
                alert(data.error || 'Authentication failed.');
            }
        } catch (error) {
            console.error('Authentication error:', error);
            alert('An error occurred during authentication.');
        }
    }

    async function handleSocialAuth(provider) {
        const username = `User (${provider})`;
        const email = `user@${provider.toLowerCase()}.com`;
        const password = 'social-auth-password';

        try {
            const response = await fetch('/auth', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username, email, password, type: 'signup' })
            });
            const data = await response.json();
            if (response.ok) {
                isLoggedIn = true;
                profile.name = username;
                profile.email = email;
                closePopup(authPopup);
                updateProfileDisplay();
                await syncLocalWithServer();
                renderChatHistory();
            } else {
                alert(data.error || `Failed to sign up with ${provider}.`);
            }
        } catch (error) {
            console.error(`Social auth error (${provider}):`, error);
            alert(`An error occurred with ${provider} authentication.`);
        }
    }

    async function handleLogout() {
        try {
            const response = await fetch('/logout', { method: 'POST' });
            if (response.ok) {
                isLoggedIn = false;
                profile = { name: 'Guest', email: '', picture: '' };
                chatHistory = JSON.parse(localStorage.getItem('chatHistory')) || [];
                updateProfileDisplay();
                startNewChat();
                renderChatHistory();
            } else {
                alert('Logout failed.');
            }
        } catch (error) {
            console.error('Logout error:', error);
            alert('An error occurred during logout.');
        }
    }

    function updateProfileDisplay() {
        profileNameDisplay.textContent = profile.name;
        profileImg.src = profile.picture || 'https://via.placeholder.com/40';
        loginBtn.style.display = isLoggedIn ? 'none' : 'block';
        signupBtn.style.display = isLoggedIn ? 'none' : 'block';
        logoutBtn.style.display = isLoggedIn ? 'block' : 'none';
        profileBtn.style.display = isLoggedIn ? 'block' : 'none';
    }

    // Profile Management Functions
    function handleProfilePictureUpload(e) {
        const file = e.target.files[0];
        if (!file || !file.type.startsWith('image/') || file.size > 2 * 1024 * 1024) {
            alert('Please upload an image file less than 2MB.');
            return;
        }
        const reader = new FileReader();
        reader.onload = () => {
            profile.picture = reader.result;
            profileImg.src = profile.picture;
        };
        reader.readAsDataURL(file);
    }

    function loadProfile() {
        profileName.value = profile.name;
        profileEmail.value = profile.email;
    }

    async function saveProfile() {
        if (profileEmail.value && !validateEmail(profileEmail.value)) {
            alert('Please enter a valid email address.');
            return;
        }
        profile.name = profileName.value || profile.name;
        profile.email = profileEmail.value || profile.email;
        try {
            const response = await fetch('/profile', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(profile)
            });
            if (response.ok) {
                closePopup(profilePopup);
                updateProfileDisplay();
                alert('Profile saved!');
            } else {
                alert('Error saving profile.');
            }
        } catch (error) {
            console.error('Error saving profile:', error);
            alert('An error occurred while saving the profile.');
        }
    }

    // Chat Functions
    function toggleSidebar() {
        sidebar.classList.toggle('hidden');
        sidebar.classList.toggle('visible');
    }

    function startNewChat() {
        currentChat = { id: Date.now().toString(), name: 'New Chat', messages: [], timestamp: new Date().toISOString() };
        chatBody.innerHTML = '';
        displayWelcomeMessage();
        saveChatHistory();
        renderChatHistory();
    }

    function displayWelcomeMessage() {
        const welcomeDiv = document.createElement('div');
        welcomeDiv.className = 'welcome-message';
        welcomeDiv.innerHTML = '<i class="fas fa-info-circle"></i> Welcome! How can I assist you with your Sri Lanka travel today?';
        chatBody.appendChild(welcomeDiv);
    }

    async function sendMessage() {
        const message = chatInput.value.trim();
        if (!message) return;

        const userMessage = { type: 'user', content: message };
        currentChat.messages.push(userMessage);
        displayMessage(userMessage);
        chatInput.value = '';

        const typingIndicator = displayTypingIndicator();
        try {
            const response = await fetch('/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message })
            });
            if (!response.ok) throw new Error('Chat response failed');
            const data = await response.json();
            typingIndicator.remove();

            const botMessages = data.messages.map(msg => ({ type: 'bot', content: msg }));
            botMessages.forEach(msg => {
                currentChat.messages.push(msg);
                displayMessage(msg);
                speak(msg.content);
            });
            saveChatHistory();
            renderChatHistory();
        } catch (error) {
            console.error('Error sending message:', error);
            typingIndicator.remove();
            displayMessage({ type: 'bot', content: 'Sorry, something went wrong!' });
        }
    }

    function displayMessage(message) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${message.type}`;
        const contentDiv = document.createElement('div');
        contentDiv.className = 'message-content';
        
        if (message.file) {
            if (message.file.type.startsWith('image/')) {
                const img = document.createElement('img');
                img.src = message.file.data;
                img.alt = 'Uploaded Image';
                contentDiv.appendChild(img);
            } else if (message.file.type.startsWith('audio/')) {
                const audio = document.createElement('audio');
                audio.controls = true;
                audio.src = message.file.data;
                contentDiv.appendChild(audio);
            } else {
                const link = document.createElement('a');
                link.href = message.file.data;
                link.download = message.file.name;
                link.textContent = `Download ${message.file.name}`;
                contentDiv.appendChild(link);
            }
            if (message.content) contentDiv.innerHTML += `<br>${message.content}`;
        } else {
            contentDiv.innerHTML = message.content;
        }
        
        messageDiv.appendChild(contentDiv);
        chatBody.appendChild(messageDiv);
        chatBody.scrollTop = chatBody.scrollHeight;
    }

    function displayTypingIndicator() {
        const typingDiv = document.createElement('div');
        typingDiv.className = 'message bot';
        const contentDiv = document.createElement('div');
        contentDiv.className = 'message-content typing-indicator';
        contentDiv.innerHTML = '<span></span><span></span><span></span>';
        typingDiv.appendChild(contentDiv);
        chatBody.appendChild(typingDiv);
        chatBody.scrollTop = chatBody.scrollHeight;
        return typingDiv;
    }

    function toggleVoiceInput() {
        if (!('SpeechRecognition' in window || 'webkitSpeechRecognition' in window)) {
            alert('Sorry, your browser doesn’t support voice input.');
            return;
        }

        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!recognition) {
            recognition = new SpeechRecognition();
            recognition.continuous = false;
            recognition.interimResults = false;
            recognition.lang = 'en-US';
            recognition.onstart = () => {
                voiceBtn.classList.add('recording');
                isRecording = true;
                console.log('Voice recording started');
            };
            recognition.onresult = (event) => {
                const transcript = event.results[0][0].transcript;
                chatInput.value = transcript;
                sendMessage();
            };
            recognition.onerror = (event) => {
                console.error('Voice recognition error:', event.error);
                alert('Voice recognition failed: ' + event.error);
                voiceBtn.classList.remove('recording');
                isRecording = false;
            };
            recognition.onend = () => {
                voiceBtn.classList.remove('recording');
                isRecording = false;
                console.log('Voice recording stopped');
            };
        }

        if (isRecording) {
            recognition.stop();
        } else {
            recognition.start();
        }
    }

    async function handleFileUpload(e) {
        const file = e.target.files[0];
        if (!file) return;

        if (file.size > 5 * 1024 * 1024) {
            alert('File size must be less than 5MB.');
            return;
        }

        const reader = new FileReader();
        reader.onload = async () => {
            const fileData = reader.result;
            const userMessage = {
                type: 'user',
                content: chatInput.value.trim(),
                file: { name: file.name, type: file.type, data: fileData }
            };
            currentChat.messages.push(userMessage);
            displayMessage(userMessage);
            chatInput.value = '';

            const formData = new FormData();
            formData.append('file', file);
            formData.append('message', userMessage.content || 'Uploaded a file');

            const typingIndicator = displayTypingIndicator();
            try {
                const response = await fetch('/chat', {
                    method: 'POST',
                    body: formData
                });
                if (!response.ok) throw new Error('Upload failed: ' + response.statusText);
                const data = await response.json();
                typingIndicator.remove();

                const botMessages = data.messages.map(msg => ({ type: 'bot', content: msg }));
                botMessages.forEach(msg => {
                    currentChat.messages.push(msg);
                    displayMessage(msg);
                });
                saveChatHistory();
                renderChatHistory();
            } catch (error) {
                console.error('Error uploading file:', error);
                typingIndicator.remove();
                displayMessage({ type: 'bot', content: 'Sorry, something went wrong with the upload!' });
            }
        };
        reader.readAsDataURL(file);
    }

    function downloadChat() {
        if (currentChat.messages.length === 0) {
            alert('No messages to download!');
            return;
        }

        const chatText = currentChat.messages.map(msg => {
            let line = `${msg.type === 'user' ? 'You' : 'Bot'}: `;
            if (msg.file) {
                line += `[File: ${msg.file.name}] `;
            }
            line += msg.content || '';
            return line;
        }).join('\n');
        const blob = new Blob([chatText], { type: 'text/plain' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${currentChat.name || 'Chat'}_${new Date().toISOString().split('T')[0]}.txt`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
    }

    function saveChatHistory() {
        if (currentChat.messages.length === 0) return;

        const existingIndex = chatHistory.findIndex(chat => chat.id === currentChat.id);
        if (existingIndex !== -1) {
            chatHistory[existingIndex] = { ...currentChat };
        } else {
            chatHistory.push({ ...currentChat });
        }
        localStorage.setItem('chatHistory', JSON.stringify(chatHistory));
        if (isLoggedIn) syncLocalWithServer();
    }

    async function syncLocalWithServer() {
        if (!isLoggedIn) return;

        try {
            const postResponse = await fetch('/chat-history', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(chatHistory)
            });
            if (!postResponse.ok) throw new Error('Failed to sync chat history to server');

            const getResponse = await fetch('/chat-history');
            if (!getResponse.ok) throw new Error('Failed to fetch chat history from server');
            const serverHistory = await getResponse.json();

            const mergedHistory = [...chatHistory];
            serverHistory.forEach(serverChat => {
                if (!mergedHistory.some(chat => chat.id === serverChat.id)) {
                    mergedHistory.push(serverChat);
                }
            });
            chatHistory = mergedHistory;
            localStorage.setItem('chatHistory', JSON.stringify(chatHistory));
            renderChatHistory();
        } catch (error) {
            console.error('Error syncing chat history:', error);
        }
    }

    function renderChatHistory() {
        historyToday.innerHTML = '';
        historyYesterday.innerHTML = '';
        historyPrevious.innerHTML = '';

        if (chatHistory.length === 0) return;

        const now = new Date();
        const oneDay = 24 * 60 * 60 * 1000;

        chatHistory.forEach(chat => {
            const chatDate = new Date(chat.timestamp);
            const diffDays = Math.floor((now - chatDate) / oneDay);
            const firstMessage = chat.messages.find(msg => msg.type === 'user')?.content || 'Chat started';

            const historyItem = document.createElement('div');
            historyItem.className = 'history-item';
            historyItem.innerHTML = `
                <span class="history-content">${chat.name || firstMessage.substring(0, 20) + (firstMessage.length > 20 ? '...' : '')}</span>
                <div class="history-actions">
                    <button class="rename-btn"><i class="fas fa-edit"></i></button>
                    <button class="delete-btn"><i class="fas fa-trash"></i></button>
                </div>
            `;

            const renameBtn = historyItem.querySelector('.rename-btn');
            const deleteBtn = historyItem.querySelector('.delete-btn');

            historyItem.addEventListener('click', (e) => {
                if (!e.target.closest('.history-actions')) {
                    currentChat = { ...chat };
                    chatBody.innerHTML = '';
                    currentChat.messages.forEach(displayMessage);
                }
            });

            renameBtn.addEventListener('click', () => {
                const newName = prompt('Enter new chat name:', chat.name || firstMessage.substring(0, 20));
                if (newName) {
                    chat.name = newName;
                    saveChatHistory();
                    renderChatHistory();
                }
            });

            deleteBtn.addEventListener('click', async () => {
                if (confirm('Are you sure you want to delete this chat?')) {
                    chatHistory = chatHistory.filter(c => c.id !== chat.id);
                    if (currentChat.id === chat.id) startNewChat();
                    localStorage.setItem('chatHistory', JSON.stringify(chatHistory));
                    if (isLoggedIn) {
                        try {
                            await fetch('/chat-history', {
                                method: 'DELETE',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({ id: chat.id })
                            });
                        } catch (error) {
                            console.error('Error deleting chat from server:', error);
                        }
                    }
                    renderChatHistory();
                }
            });

            if (diffDays === 0) historyToday.appendChild(historyItem);
            else if (diffDays === 1) historyYesterday.appendChild(historyItem);
            else if (diffDays <= 7) historyPrevious.appendChild(historyItem);
        });
    }

    // Theme Functions
    function setTheme(theme) {
        document.body.className = theme;
        localStorage.setItem('theme', theme);
        closePopup(themePopup);
    }

    function loadTheme() {
        const theme = localStorage.getItem('theme') || 'light';
        document.body.className = theme;
    }

    // Voice Output Function
    function speak(text) {
        const cleanText = text.replace(/<[^>]*>/g, '').replace(/\|.*$/g, '').trim();
        const utterance = new SpeechSynthesisUtterance(cleanText);
        utterance.lang = 'en-US';
        window.speechSynthesis.speak(utterance);
    }
});