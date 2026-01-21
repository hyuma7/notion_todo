// API base URL
const API_BASE = '';

// Utility functions
function showMessage(elementId, message, isError = false) {
    const element = document.getElementById(elementId);
    element.textContent = message;
    element.className = `result-message ${isError ? 'error' : 'success'}`;
    element.style.display = 'block';

    // Auto-hide after 5 seconds
    setTimeout(() => {
        element.style.display = 'none';
    }, 5000);
}

function showLoading(elementId) {
    const element = document.getElementById(elementId);
    element.innerHTML = '<div class="loading">読み込み中...</div>';
}

async function fetchAPI(endpoint, options = {}) {
    try {
        const response = await fetch(`${API_BASE}${endpoint}`, {
            ...options,
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            }
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || 'リクエストに失敗しました');
        }

        return data;
    } catch (error) {
        console.error('API Error:', error);
        throw error;
    }
}

// Create daily page
document.getElementById('createDailyPageBtn').addEventListener('click', async () => {
    const button = document.getElementById('createDailyPageBtn');
    button.disabled = true;
    button.textContent = '生成中...';

    try {
        const result = await fetchAPI('/api/create-daily-page', {
            method: 'POST',
            body: JSON.stringify({})
        });

        showMessage('dailyPageResult',
            `✅ ${result.data.date} のタスクページを作成しました！\nURL: ${result.data.url}`
        );

        // Refresh incomplete tasks
        await loadIncompleteTasks();
    } catch (error) {
        showMessage('dailyPageResult', `❌ エラー: ${error.message}`, true);
    } finally {
        button.disabled = false;
        button.textContent = '✨ 今日のタスクページを生成';
    }
});

// Get AI suggestion
document.getElementById('getAiSuggestionBtn').addEventListener('click', async () => {
    const button = document.getElementById('getAiSuggestionBtn');
    const resultDiv = document.getElementById('aiSuggestionResult');

    button.disabled = true;
    button.textContent = '生成中...';
    resultDiv.textContent = '🤖 AI提案を生成しています...';
    resultDiv.className = 'ai-suggestion show';

    try {
        const result = await fetchAPI('/api/ai-suggestion');
        resultDiv.textContent = `🤖 AI提案 (${new Date(result.data.generated_at).toLocaleString('ja-JP')})\n\n${result.data.suggestions}`;
    } catch (error) {
        resultDiv.textContent = `❌ エラー: ${error.message}`;
        setTimeout(() => {
            resultDiv.className = 'ai-suggestion';
        }, 3000);
    } finally {
        button.disabled = false;
        button.textContent = '🤖 AI提案を取得';
    }
});

// Load weekly progress
async function loadWeeklyProgress() {
    showLoading('weeklyProgressContainer');

    try {
        const result = await fetchAPI('/api/weekly-progress');
        const data = result.data;

        // Populate form fields
        document.getElementById('gym_count').value = data.gym_count || 0;
        document.getElementById('protein_morning').value = data.protein_morning || 0;
        document.getElementById('protein_night').value = data.protein_night || 0;
        document.getElementById('morning_banana').value = data.morning_banana || 0;
        document.getElementById('hp_cases').value = data.hp_cases || 0;
        document.getElementById('job_placements').value = data.job_placements || 0;
        document.getElementById('referrals').value = data.referrals || 0;
        document.getElementById('cafe_reading').value = data.cafe_reading || 0;
        document.getElementById('bedtime_reading').value = data.bedtime_reading || 0;

        // Display progress
        const progressHTML = `
            <div class="week-info">
                <div>
                    <strong>週: ${data.week_id}</strong>
                    (${data.start_date} 〜 ${data.end_date})
                </div>
                ${data.page_url ? `<a href="${data.page_url}" target="_blank">Notionで開く →</a>` : ''}
            </div>
            <div class="progress-grid">
                <div class="progress-item">
                    <h4>🏋️ ジム回数</h4>
                    <div class="progress-value">${data.gym_count || 0}</div>
                </div>
                <div class="progress-item">
                    <h4>🥛 プロテイン朝</h4>
                    <div class="progress-value">${data.protein_morning || 0}</div>
                </div>
                <div class="progress-item">
                    <h4>🥛 プロテイン夜</h4>
                    <div class="progress-value">${data.protein_night || 0}</div>
                </div>
                <div class="progress-item">
                    <h4>🍌 朝バナナ</h4>
                    <div class="progress-value">${data.morning_banana || 0}</div>
                </div>
                <div class="progress-item">
                    <h4>💼 HP案件獲得</h4>
                    <div class="progress-value">${data.hp_cases || 0}</div>
                </div>
                <div class="progress-item">
                    <h4>🎯 転職成立</h4>
                    <div class="progress-value">${data.job_placements || 0}</div>
                </div>
                <div class="progress-item">
                    <h4>🤝 いおり紹介</h4>
                    <div class="progress-value">${data.referrals || 0}</div>
                </div>
                <div class="progress-item">
                    <h4>☕ カフェ読書</h4>
                    <div class="progress-value">${data.cafe_reading || 0}</div>
                </div>
                <div class="progress-item">
                    <h4>📚 寝る前読書</h4>
                    <div class="progress-value">${data.bedtime_reading || 0}</div>
                </div>
            </div>
        `;

        document.getElementById('weeklyProgressContainer').innerHTML = progressHTML;
        document.getElementById('progressUpdateForm').style.display = 'block';
    } catch (error) {
        document.getElementById('weeklyProgressContainer').innerHTML =
            `<div class="result-message error">❌ エラー: ${error.message}</div>`;
    }
}

// Update weekly progress
document.getElementById('updateProgressBtn').addEventListener('click', async () => {
    const button = document.getElementById('updateProgressBtn');
    button.disabled = true;
    button.textContent = '保存中...';

    try {
        const updates = {
            gym_count: parseInt(document.getElementById('gym_count').value) || 0,
            protein_morning: parseInt(document.getElementById('protein_morning').value) || 0,
            protein_night: parseInt(document.getElementById('protein_night').value) || 0,
            morning_banana: parseInt(document.getElementById('morning_banana').value) || 0,
            hp_cases: parseInt(document.getElementById('hp_cases').value) || 0,
            job_placements: parseInt(document.getElementById('job_placements').value) || 0,
            referrals: parseInt(document.getElementById('referrals').value) || 0,
            cafe_reading: parseInt(document.getElementById('cafe_reading').value) || 0,
            bedtime_reading: parseInt(document.getElementById('bedtime_reading').value) || 0
        };

        await fetchAPI('/api/update-weekly-progress', {
            method: 'POST',
            body: JSON.stringify({ updates })
        });

        // Reload progress
        await loadWeeklyProgress();

        // Show success message
        const tempMessage = document.createElement('div');
        tempMessage.className = 'result-message success';
        tempMessage.textContent = '✅ 進捗を保存しました！';
        button.parentElement.appendChild(tempMessage);

        setTimeout(() => {
            tempMessage.remove();
        }, 3000);
    } catch (error) {
        const tempMessage = document.createElement('div');
        tempMessage.className = 'result-message error';
        tempMessage.textContent = `❌ エラー: ${error.message}`;
        button.parentElement.appendChild(tempMessage);

        setTimeout(() => {
            tempMessage.remove();
        }, 3000);
    } finally {
        button.disabled = false;
        button.textContent = '💾 進捗を保存';
    }
});

// Refresh weekly progress
document.getElementById('refreshWeeklyBtn').addEventListener('click', loadWeeklyProgress);

// Load incomplete tasks
async function loadIncompleteTasks() {
    showLoading('incompleteTasksContainer');

    try {
        const result = await fetchAPI('/api/incomplete-tasks');
        const tasks = result.data;

        if (tasks.length === 0) {
            document.getElementById('incompleteTasksContainer').innerHTML =
                '<div class="result-message success">🎉 未完了タスクはありません！</div>';
            return;
        }

        const tasksHTML = tasks.map(task => {
            const priorityClass = task.priority === '高' ? 'high' :
                                 task.priority === '中' ? 'medium' : 'low';

            return `
                <div class="task-item">
                    <div class="task-header">
                        <div>
                            <div class="task-title">
                                <a href="${task.url}" target="_blank">${task.title}</a>
                            </div>
                            <div class="task-meta">
                                ${task.category ? `<span class="task-badge badge-category">${task.category}</span>` : ''}
                                ${task.status ? `<span class="task-badge badge-status">${task.status}</span>` : ''}
                                ${task.priority ? `<span class="task-badge badge-priority ${priorityClass}">優先度: ${task.priority}</span>` : ''}
                            </div>
                        </div>
                    </div>
                    <div class="task-meta">
                        ${task.deadline ? `<span>📅 期限: ${task.deadline}</span>` : ''}
                        ${task.estimated_hours ? `<span>⏱️ ${task.estimated_hours}時間</span>` : ''}
                    </div>
                </div>
            `;
        }).join('');

        document.getElementById('incompleteTasksContainer').innerHTML = tasksHTML;
    } catch (error) {
        document.getElementById('incompleteTasksContainer').innerHTML =
            `<div class="result-message error">❌ エラー: ${error.message}</div>`;
    }
}

// Refresh incomplete tasks
document.getElementById('refreshTasksBtn').addEventListener('click', loadIncompleteTasks);

// Create task form
document.getElementById('createTaskForm').addEventListener('submit', async (e) => {
    e.preventDefault();

    const taskName = document.getElementById('taskName').value;
    const category = document.getElementById('taskCategory').value;
    const estimatedHours = document.getElementById('taskEstimatedHours').value;
    const deadline = document.getElementById('taskDeadline').value;
    const priority = document.getElementById('taskPriority').value;

    const submitButton = e.target.querySelector('button[type="submit"]');
    submitButton.disabled = true;
    submitButton.textContent = '作成中...';

    try {
        const result = await fetchAPI('/api/create-task', {
            method: 'POST',
            body: JSON.stringify({
                task_name: taskName,
                category: category,
                estimated_hours: estimatedHours ? parseFloat(estimatedHours) : null,
                deadline: deadline || null,
                priority: priority || null
            })
        });

        showMessage('createTaskResult',
            `✅ タスク「${taskName}」を作成しました！\nURL: ${result.data.url}`
        );

        // Reset form
        e.target.reset();

        // Reload incomplete tasks
        await loadIncompleteTasks();
    } catch (error) {
        showMessage('createTaskResult', `❌ エラー: ${error.message}`, true);
    } finally {
        submitButton.disabled = false;
        submitButton.textContent = '✅ タスクを作成';
    }
});

// Initialize on page load
window.addEventListener('DOMContentLoaded', () => {
    loadWeeklyProgress();
    loadIncompleteTasks();

    // Update webhook URL based on current location
    const webhookUrl = `${window.location.origin}/api/slack/events`;
    document.getElementById('webhookUrl').textContent = webhookUrl;
});
