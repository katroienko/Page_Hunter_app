// Document Analysis Agent - Frontend JavaScript

const API_BASE = 'http://localhost:5000/api';
let currentDocId = null;
let avatarEnabled = false;

// DOM Elements
const uploadArea = document.getElementById('uploadArea');
const fileInput = document.getElementById('fileInput');
const documentInfo = document.getElementById('documentInfo');
const docName = document.getElementById('docName');
const docPages = document.getElementById('docPages');
const docChunks = document.getElementById('docChunks');
const questionInput = document.getElementById('questionInput');
const topicInput = document.getElementById('topicInput');
const askBtn = document.getElementById('askBtn');
const findBtn = document.getElementById('findBtn');
const results = document.getElementById('results');
const loading = document.getElementById('loading');
const avatarSection = document.getElementById('avatarSection');
const avatarStatus = document.getElementById('avatarStatus');
const setupAvatarBtn = document.getElementById('setupAvatarBtn');
const startAvatarBtn = document.getElementById('startAvatarBtn');
const stopAvatarBtn = document.getElementById('stopAvatarBtn');
const avatarSessionInfo = document.getElementById('avatarSessionInfo');
const sessionUrl = document.getElementById('sessionUrl');
const languageSelect = document.getElementById('languageSelect');
const enableTTS = document.getElementById('enableTTS');

// Initialize
checkHealth();

// Event Listeners
fileInput.addEventListener('change', handleFileSelect);
askBtn.addEventListener('click', askQuestion);
findBtn.addEventListener('click', findTopic);
questionInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') askQuestion();
});
topicInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') findTopic();
});

// Avatar controls
setupAvatarBtn.addEventListener('click', setupAvatar);
startAvatarBtn.addEventListener('click', startAvatarSession);
stopAvatarBtn.addEventListener('click', stopAvatarSession);

// Functions
async function checkHealth() {
    try {
        const response = await fetch(`${API_BASE}/health`);
        const data = await response.json();

        if (data.avatar_enabled) {
            avatarEnabled = true;
            avatarSection.style.display = 'block';
            avatarStatus.textContent = 'Available - Click Setup';
            avatarStatus.className = 'status info';
        }
    } catch (error) {
        console.error('Health check failed:', error);
    }
}

function handleFileSelect(e) {
    const files = e.target.files;
    if (files.length > 0) {
        handleFile(files[0]);
    }
}

async function handleFile(file) {
    if (!file.name.endsWith('.pdf')) {
        showError('Please upload a PDF file');
        return;
    }

    const formData = new FormData();
    formData.append('file', file);

    showLoading();

    try {
        const response = await fetch(`${API_BASE}/upload`, {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (data.success) {
            currentDocId = data.doc_id;
            docName.textContent = data.filename;
            docPages.textContent = data.pages;
            docChunks.textContent = data.chunks;
            documentInfo.classList.add('active');

            // Enable query buttons
            askBtn.disabled = false;
            findBtn.disabled = false;

            showSuccess(`Document uploaded successfully! ${data.pages} pages processed.`);
        } else {
            showError(data.error || 'Upload failed');
        }
    } catch (error) {
        showError(`Upload error: ${error.message}`);
    } finally {
        hideLoading();
    }
}

async function askQuestion() {
    if (!currentDocId) {
        showError('Please upload a document first');
        return;
    }

    const question = questionInput.value.trim();
    if (!question) {
        showError('Please enter a question');
        return;
    }

    const selectedLanguage = languageSelect.value;

    showLoading();

    try {
        const response = await fetch(`${API_BASE}/ask`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                doc_id: currentDocId,
                question: question,
                language: selectedLanguage,
                tts: enableTTS.checked
            })
        });

        const data = await response.json();

        console.log('=== FULL RAW RESPONSE ===');
        console.log(JSON.stringify(data, null, 2));
        console.log('=========================');

        if (data.success) {
            console.log('Response received:', {
                hasAudio: !!data.audio,
                hasAudioSections: !!data.audio_sections,
                audioSectionKeys: data.audio_sections ? Object.keys(data.audio_sections) : [],
                ttsError: data.tts_error
            });

            if (data.audio_sections) {
                console.log('Audio sections detail:');
                for (let key in data.audio_sections) {
                    const val = data.audio_sections[key];
                    console.log(`  ${key}: ${val ? val.substring(0, 50) + '... (length: ' + val.length + ')' : 'null/empty'}`);
                }
            }

            // Show TTS error to user if present
            if (data.tts_error) {
                console.error('TTS Error:', data.tts_error);
                showError(`TTS generation failed: ${data.tts_error}. Try disabling TTS checkbox.`);
            }

            displayResult({
                type: 'answer',
                title: `Q: ${question}`,
                content: data.answer,
                citations: data.citations,
                pages: data.pages_used,
                audio: data.audio,
                audioSections: data.audio_sections,
                audioFormat: data.audio_format
            });
        } else {
            showError(data.error || 'Query failed');
        }
    } catch (error) {
        showError(`Error: ${error.message}`);
    } finally {
        hideLoading();
    }
}

async function findTopic() {
    if (!currentDocId) {
        showError('Please upload a document first');
        return;
    }

    const topic = topicInput.value.trim();
    if (!topic) {
        showError('Please enter a topic');
        return;
    }

    const selectedLanguage = languageSelect.value;

    showLoading();

    try {
        const response = await fetch(`${API_BASE}/find`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                doc_id: currentDocId,
                topic: topic,
                language: selectedLanguage,
                tts: enableTTS.checked
            })
        });

        const data = await response.json();

        if (data.success) {
            displayResult({
                type: 'find',
                title: `All mentions of: "${topic}"`,
                content: data.summary,
                totalFound: data.total_found,
                pages: data.pages,
                audio: data.audio,
                audioSections: data.audio_sections,
                audioFormat: data.audio_format
            });
        } else {
            showError(data.error || 'Search failed');
        }
    } catch (error) {
        showError(`Error: ${error.message}`);
    } finally {
        hideLoading();
    }
}

async function setupAvatar() {
    showLoading();

    try {
        const response = await fetch(`${API_BASE}/avatar/setup`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });

        const data = await response.json();

        if (data.success) {
            avatarStatus.textContent = '✅ Avatar Ready';
            avatarStatus.className = 'status success';
            startAvatarBtn.disabled = false;
            showSuccess('Avatar setup complete!');
        } else {
            showError(data.error || 'Avatar setup failed');
        }
    } catch (error) {
        showError(`Error: ${error.message}`);
    } finally {
        hideLoading();
    }
}

async function startAvatarSession() {
    showLoading();

    try {
        const response = await fetch(`${API_BASE}/avatar/start`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });

        const data = await response.json();

        if (data.success) {
            avatarStatus.textContent = '🎥 Session Active';
            avatarStatus.className = 'status success';
            startAvatarBtn.disabled = true;
            stopAvatarBtn.disabled = false;

            if (data.url) {
                sessionUrl.href = data.url;
                sessionUrl.textContent = data.url;
                avatarSessionInfo.style.display = 'block';
            }

            showSuccess('Avatar session started! Open the URL to interact.');
        } else {
            showError(data.error || 'Failed to start session');
        }
    } catch (error) {
        showError(`Error: ${error.message}`);
    } finally {
        hideLoading();
    }
}

async function stopAvatarSession() {
    showLoading();

    try {
        const response = await fetch(`${API_BASE}/avatar/stop`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });

        const data = await response.json();

        avatarStatus.textContent = '⏸️ Session Stopped';
        avatarStatus.className = 'status info';
        startAvatarBtn.disabled = false;
        stopAvatarBtn.disabled = true;
        avatarSessionInfo.style.display = 'none';

        showSuccess('Avatar session stopped');
    } catch (error) {
        showError(`Error: ${error.message}`);
    } finally {
        hideLoading();
    }
}

function displayResult(data) {
    let audioHTML = '';

    console.log('DisplayResult called with data:', {
        hasAudioSections: !!data.audioSections,
        audioSections: data.audioSections,
        hasAudio: !!data.audio
    });

    // Check if we have separate audio sections (bilingual)
    if (data.audioSections && Object.keys(data.audioSections).length > 0) {
        if (data.audioSections.full) {
            // Single language audio
            console.log('Displaying full audio');
            audioHTML = `
                <div class="audio-player" style="margin-top: 15px; padding: 10px; background: #f0f4ff; border-radius: 6px;">
                    <div style="display: flex; align-items: center; gap: 10px;">
                        <button onclick="playAudio(this)" class="btn" style="width: auto; padding: 8px 16px; margin: 0;">
                            🔊 Play Audio
                        </button>
                        <span style="color: #666; font-size: 0.9rem;">AI-generated voice response</span>
                    </div>
                    <audio style="display: none;" data-audio="${data.audioSections.full}"></audio>
                </div>
            `;
        } else {
            // Multiple language sections
            const sections = [];

            if (data.audioSections.english) {
                console.log('Adding English audio section');
                sections.push({
                    label: '🇬🇧 English Audio',
                    audio: data.audioSections.english
                });
            }

            if (data.audioSections.second_language) {
                console.log('Adding second language audio section');
                sections.push({
                    label: '🇺🇦 Ukrainian Audio',
                    audio: data.audioSections.second_language
                });
            }

            if (sections.length > 0) {
                console.log(`Displaying ${sections.length} audio sections`);
                audioHTML = `
                    <div class="audio-player" style="margin-top: 15px; padding: 15px; background: #f0f4ff; border-radius: 6px;">
                        <div style="color: #667eea; font-weight: 600; margin-bottom: 10px;">🎙️ Audio Sections:</div>
                        ${sections.map((section, idx) => `
                            <div style="margin-bottom: 10px;">
                                <button onclick="playAudio(this)" class="btn" style="width: auto; padding: 8px 16px; margin: 0;">
                                    🔊 ${section.label}
                                </button>
                                <audio style="display: none;" data-audio="${section.audio}"></audio>
                            </div>
                        `).join('')}
                    </div>
                `;
            }
        }
    } else if (data.audio) {
        // Legacy: single audio field
        console.log('Displaying legacy audio');
        audioHTML = `
            <div class="audio-player" style="margin-top: 15px; padding: 10px; background: #f0f4ff; border-radius: 6px;">
                <div style="display: flex; align-items: center; gap: 10px;">
                    <button onclick="playAudio(this)" class="btn" style="width: auto; padding: 8px 16px; margin: 0;">
                        🔊 Play Audio
                    </button>
                    <span style="color: #666; font-size: 0.9rem;">AI-generated voice response</span>
                </div>
                <audio style="display: none;" data-audio="${data.audio}"></audio>
            </div>
        `;
    } else {
        console.log('No audio data available to display');
    }

    const resultHTML = `
        <div class="result-item">
            <h3>${data.title}</h3>
            <p>${data.content}</p>
            ${data.citations ? `
                <div class="citations">
                    <strong>📖 Sources:</strong> ${data.citations.join(', ')}
                </div>
            ` : ''}
            ${data.totalFound ? `
                <div class="citations">
                    <strong>📊 Total mentions:</strong> ${data.totalFound} |
                    <strong>📄 Pages:</strong> ${data.pages.join(', ')}
                </div>
            ` : ''}
            ${data.pages && !data.totalFound ? `
                <div class="citations">
                    <strong>📄 Pages:</strong> ${data.pages.join(', ')}
                </div>
            ` : ''}
            ${audioHTML}
        </div>
    `;

    results.innerHTML = resultHTML + results.innerHTML;
}

function playAudio(button) {
    console.log('playAudio called, button:', button);

    // Find the audio element - it should be the next sibling of the button
    const audioPlayer = button.nextElementSibling;

    console.log('audioPlayer element:', audioPlayer);
    console.log('audioPlayer tagName:', audioPlayer ? audioPlayer.tagName : 'null');

    const audioBase64 = audioPlayer ? audioPlayer.getAttribute('data-audio') : null;

    console.log('audioPlayer element:', audioPlayer);
    console.log('audioBase64 value:', audioBase64 ? `${audioBase64.substring(0, 50)}... (length: ${audioBase64.length})` : 'null/undefined');

    if (!audioBase64 || audioBase64 === 'undefined' || audioBase64 === 'null') {
        console.error('No audio data available');
        console.error('Please check: 1) TTS checkbox is enabled, 2) ELEVENLABS_API_KEY is set in .env, 3) Check console for TTS errors');
        button.textContent = '❌ No Audio Data';
        setTimeout(() => {
            const originalText = button.textContent.includes('English') ? button.textContent : '🔊 Play Audio';
            button.textContent = originalText.replace('❌ No Audio Data', '🔊');
        }, 3000);
        return;
    }

    if (audioPlayer.src) {
        // Audio already loaded, just play
        if (audioPlayer.paused) {
            audioPlayer.play().catch(err => {
                console.error('Audio play failed:', err);
                button.textContent = '❌ Play Failed';
            });
            button.textContent = '⏸️ Pause';
        } else {
            audioPlayer.pause();
            button.textContent = '🔊 Play Audio';
        }
    } else {
        // Load and play audio
        console.log('Loading audio, base64 length:', audioBase64.length);
        button.textContent = '⏳ Loading...';
        button.disabled = true;

        try {
            const audioBlob = base64ToBlob(audioBase64, 'audio/mpeg');
            const audioUrl = URL.createObjectURL(audioBlob);
            audioPlayer.src = audioUrl;

            audioPlayer.onloadeddata = () => {
                console.log('Audio loaded successfully');
                audioPlayer.play().catch(err => {
                    console.error('Audio play failed:', err);
                    button.textContent = '❌ Play Failed';
                    button.disabled = false;
                });
                button.textContent = '⏸️ Pause';
                button.disabled = false;
            };

            audioPlayer.onerror = (e) => {
                console.error('Audio loading error:', e);
                button.textContent = '❌ Load Failed';
                button.disabled = false;
            };

            audioPlayer.onended = () => {
                button.textContent = '🔊 Play Audio';
            };

            audioPlayer.onpause = () => {
                button.textContent = '🔊 Play Audio';
            };

            audioPlayer.onplay = () => {
                button.textContent = '⏸️ Pause';
            };
        } catch (error) {
            console.error('Error processing audio:', error);
            button.textContent = '❌ Error';
            button.disabled = false;
        }
    }
}

function base64ToBlob(base64, contentType) {
    const byteCharacters = atob(base64);
    const byteArrays = [];

    for (let offset = 0; offset < byteCharacters.length; offset += 512) {
        const slice = byteCharacters.slice(offset, offset + 512);
        const byteNumbers = new Array(slice.length);

        for (let i = 0; i < slice.length; i++) {
            byteNumbers[i] = slice.charCodeAt(i);
        }

        const byteArray = new Uint8Array(byteNumbers);
        byteArrays.push(byteArray);
    }

    return new Blob(byteArrays, { type: contentType });
}

function showSuccess(message) {
    displayResult({
        type: 'success',
        title: '✅ Success',
        content: message
    });
}

function showError(message) {
    displayResult({
        type: 'error',
        title: '❌ Error',
        content: message
    });
}

function showLoading() {
    loading.classList.add('active');
}

function hideLoading() {
    loading.classList.remove('active');
}
