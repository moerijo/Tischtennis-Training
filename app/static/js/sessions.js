/**
 * Alpine.js Sessions Dashboard Component
 * Manages Training Session Creation, Display, and Management
 *
 * Features:
 * - Load and display all sessions
 * - Generate rule-based sessions
 * - Generate AI-powered sessions
 * - View session details
 * - Delete sessions
 * - Error and success handling
 *
 * Usage: Include this file after Alpine.js and ai_modal.js are loaded
 * Then use in HTML: <div x-data="sessionsDashboard()" @init="init()">...</div>
 */

// Define the sessionsDashboard Alpine component
// Registered inside alpine:init: Alpine's CDN bundle starts scanning the
// DOM synchronously as soon as its own (deferred) script runs, which can
// race ahead of a sibling <script> that registers this component.
document.addEventListener('alpine:init', () => {
Alpine.data('sessionsDashboard', () => ({
    // State
    level: 'beginner',
    focusInput: '',
    focusTechniques: [],
    sessions: [],
    selectedSession: null,
    isLoading: false,
    errorMessage: '',
    successMessage: '',
    currentOffset: 0,
    totalSessions: 0,
    limit: 10,

    // Lifecycle
    init() {
        // Load sessions on initialization
        this.loadSessions();

        // Listen for AI session generation event from AI Modal (Task 14)
        this.$listen('generate-ai-session', (data) => {
            this.generateAISession(data.provider);
        });

        // Auto-clear error messages after 4 seconds
        this.$watch('errorMessage', (value) => {
            if (value) {
                setTimeout(() => {
                    this.errorMessage = '';
                }, 4000);
            }
        });

        // Auto-clear success messages after 3 seconds
        this.$watch('successMessage', (value) => {
            if (value) {
                setTimeout(() => {
                    this.successMessage = '';
                }, 3000);
            }
        });
    },

    /**
     * Update focus techniques array from input string
     */
    updateFocusTechniques() {
        this.focusTechniques = this.focusInput
            .split(',')
            .map(t => t.trim())
            .filter(t => t.length > 0);
    },

    /**
     * Format ISO date string to readable format
     * @param {string} dateString - ISO date string
     * @returns {string} - Formatted date (e.g., "Aug 5, 2026")
     */
    formatDate(dateString) {
        try {
            const date = new Date(dateString);
            return date.toLocaleDateString('en-US', {
                year: 'numeric',
                month: 'short',
                day: 'numeric'
            });
        } catch (e) {
            return dateString;
        }
    },

    /**
     * Load all sessions for the current user
     */
    async loadSessions() {
        this.isLoading = true;
        this.errorMessage = '';

        try {
            const response = await fetch(
                `/api/sessions?limit=${this.limit}&offset=${this.currentOffset}`,
                {
                    method: 'GET',
                    headers: {
                        'Content-Type': 'application/json'
                    }
                }
            );

            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new Error(
                    errorData.error || `Failed to load sessions (HTTP ${response.status})`
                );
            }

            const data = await response.json();
            this.sessions = data.sessions || [];
            this.totalSessions = data.total || 0;

            console.log(
                `Loaded ${this.sessions.length} sessions (total: ${this.totalSessions})`
            );
        } catch (error) {
            this.errorMessage = 'Failed to load sessions: ' + error.message;
            console.error('Error loading sessions:', error);
            this.sessions = [];
        } finally {
            this.isLoading = false;
        }
    },

    /**
     * Generate a rule-based training session
     */
    async generateRuleBasedSession() {
        if (this.isLoading) return;

        this.isLoading = true;
        this.errorMessage = '';
        this.successMessage = '';

        try {
            // Validate level
            if (!this.level || !['beginner', 'advanced'].includes(this.level)) {
                throw new Error('Please select a valid level');
            }

            // Prepare request data
            const requestData = {
                level: this.level,
                focus_techniques: this.focusTechniques || []
            };

            console.log('Generating rule-based session:', requestData);

            const response = await fetch('/api/sessions/generate', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(requestData)
            });

            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new Error(
                    errorData.error || `Failed to generate session (HTTP ${response.status})`
                );
            }

            const data = await response.json();
            console.log('Session generated:', data);

            // Add new session to the top of the list
            this.sessions.unshift(data);
            this.totalSessions += 1;

            // Show success message
            this.successMessage = `Rule-based session "${data.title}" generated successfully!`;

            // Clear inputs
            this.level = 'beginner';
            this.focusInput = '';
            this.focusTechniques = [];
        } catch (error) {
            this.errorMessage = 'Error generating session: ' + error.message;
            console.error('Error generating rule-based session:', error);
        } finally {
            this.isLoading = false;
        }
    },

    /**
     * Generate an AI-powered training session
     * @param {string} provider - AI provider: 'claude', 'gpt4', or 'gemini'
     */
    async generateAISession(provider) {
        if (this.isLoading) return;

        this.isLoading = true;
        this.errorMessage = '';
        this.successMessage = '';

        try {
            // Validate inputs
            if (!provider || !['claude', 'gpt4', 'gemini'].includes(provider)) {
                throw new Error('Invalid AI provider');
            }

            if (!this.level || !['beginner', 'advanced'].includes(this.level)) {
                throw new Error('Please select a valid level');
            }

            // Prepare request data
            const requestData = {
                provider: provider,
                level: this.level,
                focus_techniques: this.focusTechniques || []
            };

            console.log('Generating AI session:', requestData);

            const response = await fetch('/api/sessions/generate-ai', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(requestData)
            });

            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new Error(
                    errorData.error || `Failed to generate AI session (HTTP ${response.status})`
                );
            }

            const data = await response.json();
            console.log('AI Session generated:', data);

            // Add new session to the top of the list
            this.sessions.unshift(data);
            this.totalSessions += 1;

            // Show success message
            const providerName =
                provider === 'claude'
                    ? 'Claude'
                    : provider === 'gpt4'
                      ? 'GPT-4'
                      : 'Gemini';
            this.successMessage = `AI session (${providerName}) "${data.title}" generated successfully!`;

            // Clear inputs
            this.level = 'beginner';
            this.focusInput = '';
            this.focusTechniques = [];
        } catch (error) {
            this.errorMessage = 'Error generating AI session: ' + error.message;
            console.error('Error generating AI session:', error);
        } finally {
            this.isLoading = false;
        }
    },

    /**
     * View session details - fetch full session data and display in modal
     * @param {object} session - Session summary object
     */
    async viewSession(session) {
        this.errorMessage = '';

        try {
            console.log('Loading session details for:', session.session_id);

            const response = await fetch(`/api/sessions/${session.session_id}`, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json'
                }
            });

            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new Error(
                    errorData.error || `Failed to load session details (HTTP ${response.status})`
                );
            }

            const data = await response.json();
            console.log('Session details loaded:', data);

            // Set selected session to display in modal
            this.selectedSession = data;
        } catch (error) {
            this.errorMessage = 'Failed to load session details: ' + error.message;
            console.error('Error loading session details:', error);
        }
    },

    /**
     * Delete a session
     * @param {string} sessionId - Session ID to delete
     */
    async deleteSession(sessionId) {
        // Confirm deletion
        if (!confirm('Are you sure you want to delete this session? This action cannot be undone.')) {
            return;
        }

        this.errorMessage = '';
        this.successMessage = '';

        try {
            console.log('Deleting session:', sessionId);

            const response = await fetch(`/api/sessions/${sessionId}`, {
                method: 'DELETE',
                headers: {
                    'Content-Type': 'application/json'
                }
            });

            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new Error(
                    errorData.error || `Failed to delete session (HTTP ${response.status})`
                );
            }

            console.log('Session deleted successfully');

            // Remove session from list
            this.sessions = this.sessions.filter(s => s.session_id !== sessionId);
            this.totalSessions = Math.max(0, this.totalSessions - 1);

            // Close detail modal if open
            if (this.selectedSession && this.selectedSession.session_id === sessionId) {
                this.selectedSession = null;
            }

            // Show success message
            this.successMessage = 'Session deleted successfully';
        } catch (error) {
            this.errorMessage = 'Error deleting session: ' + error.message;
            console.error('Error deleting session:', error);
        }
    },

    /**
     * Pagination - Load next page
     */
    loadNextPage() {
        if (this.currentOffset + this.limit < this.totalSessions) {
            this.currentOffset += this.limit;
            this.loadSessions();
        }
    },

    /**
     * Pagination - Load previous page
     */
    loadPreviousPage() {
        if (this.currentOffset > 0) {
            this.currentOffset = Math.max(0, this.currentOffset - this.limit);
            this.loadSessions();
        }
    }
}));
});

/**
 * Helper function to initialize AI modal HTML
 * Call this to inject the AI modal into the page
 */
function initializeAIModal() {
    fetch('/api/ai-modal')
        .then(response => response.text())
        .then(html => {
            const container = document.getElementById('ai-modal-container');
            if (container) {
                container.innerHTML = html;
                // Re-initialize Alpine.js for newly added content
                Alpine.scan();
            }
        })
        .catch(error => console.error('Failed to load AI modal:', error));
}

// Auto-initialize AI modal when page loads
document.addEventListener('DOMContentLoaded', () => {
    // The AI modal HTML should be served directly in dashboard.html
    // but this function is available as a fallback
    console.log('Sessions dashboard initialized');
});
