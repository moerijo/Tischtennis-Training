/**
 * Alpine.js AI Modal Component
 * Manages AI Provider selection and API Key management
 *
 * Usage: Include this file after Alpine.js is loaded
 * Then use in HTML: <div x-data="aiModal()">...</div>
 */

// Define the aiModal Alpine component
// Registered inside alpine:init: Alpine's CDN bundle starts scanning the
// DOM synchronously as soon as its own (deferred) script runs, which can
// race ahead of a sibling <script> that registers this component.
document.addEventListener('alpine:init', () => {
Alpine.data('aiModal', () => ({
    // State
    isOpen: false,
    selectedProvider: 'claude',
    apiKey: '',
    savedKeys: {
        'claude': false,
        'gpt4': false,
        'gemini': false
    },
    errorMessage: '',
    successMessage: '',
    isLoading: false,

    // Lifecycle
    init() {
        // Load saved keys when component initializes
        this.loadSavedKeys();

        // Auto-clear error messages after 3 seconds
        this.$watch('errorMessage', (value) => {
            if (value) {
                setTimeout(() => {
                    this.errorMessage = '';
                }, 3000);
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
     * Open the modal
     */
    openModal() {
        this.isOpen = true;
        this.apiKey = '';
        this.errorMessage = '';
        this.successMessage = '';
        // Reload saved keys to ensure they're current
        this.loadSavedKeys();
    },

    /**
     * Close the modal
     */
    closeModal() {
        this.isOpen = false;
        this.apiKey = '';
        this.errorMessage = '';
        this.successMessage = '';
    },

    /**
     * Change selected provider
     * @param {string} provider - Provider identifier: 'claude', 'gpt4', or 'gemini'
     */
    selectProvider(provider) {
        this.selectedProvider = provider;
        this.apiKey = '';
        this.errorMessage = '';
        this.successMessage = '';
    },

    /**
     * Validate API key format and length
     * @param {string} key - The API key to validate
     * @returns {object} - {valid: boolean, message: string}
     */
    validateApiKey(key) {
        if (!key || key.trim().length === 0) {
            return {
                valid: false,
                message: 'API Key cannot be empty'
            };
        }

        if (key.length < 10) {
            return {
                valid: false,
                message: 'API Key must be at least 10 characters long'
            };
        }

        // Provider-specific validation
        const provider = this.selectedProvider;

        if (provider === 'claude' && !key.startsWith('sk-')) {
            return {
                valid: false,
                message: 'Claude API keys should start with "sk-"'
            };
        }

        if (provider === 'gpt4' && !key.startsWith('sk-')) {
            return {
                valid: false,
                message: 'OpenAI API keys should start with "sk-"'
            };
        }

        return {
            valid: true,
            message: ''
        };
    },

    /**
     * Mask API key for display (show only last 4 chars)
     * @param {string} key - The API key to mask
     * @returns {string} - Masked key like "sk-...xxxx"
     */
    maskApiKey(key) {
        if (!key || key.length < 8) {
            return key;
        }
        const lastFour = key.slice(-4);
        const prefix = key.substring(0, key.indexOf('-') + 1);
        return `${prefix}...${lastFour}`;
    },

    /**
     * Save API key for the current provider
     */
    async saveApiKey() {
        // Validate API key
        const validation = this.validateApiKey(this.apiKey);
        if (!validation.valid) {
            this.errorMessage = validation.message;
            return;
        }

        this.isLoading = true;
        this.errorMessage = '';
        this.successMessage = '';

        try {
            const response = await fetch('/api/trainer/api-keys', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    provider: this.selectedProvider,
                    api_key: this.apiKey
                })
            });

            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new Error(errorData.error || `Failed to save API key (${response.status})`);
            }

            // Success
            this.successMessage = `${this.selectedProvider.toUpperCase()} API key saved successfully!`;
            this.savedKeys[this.selectedProvider] = true;
            this.apiKey = '';
        } catch (error) {
            this.errorMessage = `Error saving API key: ${error.message}`;
            console.error('Error saving API key:', error);
        } finally {
            this.isLoading = false;
        }
    },

    /**
     * Delete API key for a specific provider
     * @param {string} provider - Provider identifier
     */
    async deleteApiKey(provider) {
        // Confirm deletion
        if (!confirm(`Are you sure you want to delete the ${provider.toUpperCase()} API key?`)) {
            return;
        }

        this.isLoading = true;
        this.errorMessage = '';
        this.successMessage = '';

        try {
            const response = await fetch(`/api/trainer/api-keys/${provider}`, {
                method: 'DELETE',
                headers: {
                    'Content-Type': 'application/json'
                }
            });

            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new Error(errorData.error || `Failed to delete API key (${response.status})`);
            }

            // Success
            this.successMessage = `${provider.toUpperCase()} API key deleted successfully!`;
            this.savedKeys[provider] = false;
        } catch (error) {
            this.errorMessage = `Error deleting API key: ${error.message}`;
            console.error('Error deleting API key:', error);
        } finally {
            this.isLoading = false;
        }
    },

    /**
     * Load saved API keys from the server
     */
    async loadSavedKeys() {
        try {
            const response = await fetch('/api/trainer/api-keys', {
                method: 'GET'
            });

            if (!response.ok) {
                console.warn('Failed to load saved API keys');
                return;
            }

            const data = await response.json();
            // Expected format: { 'claude': true, 'gpt4': false, 'gemini': true }
            this.savedKeys = {
                'claude': data.claude || false,
                'gpt4': data.gpt4 || false,
                'gemini': data.gemini || false
            };
        } catch (error) {
            console.error('Error loading saved API keys:', error);
        }
    },

    /**
     * Generate session with selected provider and API key
     */
    generateSession() {
        // Check if we have an API key (either provided or saved)
        const hasProvidedKey = this.apiKey && this.apiKey.trim().length > 0;
        const hasSavedKey = this.savedKeys[this.selectedProvider];

        if (!hasProvidedKey && !hasSavedKey) {
            this.errorMessage = `Please provide an API key for ${this.selectedProvider.toUpperCase()} or use the saved key`;
            return;
        }

        // If a new key is provided, validate it
        if (hasProvidedKey) {
            const validation = this.validateApiKey(this.apiKey);
            if (!validation.valid) {
                this.errorMessage = validation.message;
                return;
            }
        }

        // Dispatch event to trigger session generation
        this.$dispatch('generate-ai-session', {
            provider: this.selectedProvider,
            useSavedKey: hasSavedKey && !hasProvidedKey
        });

        // Close modal after successful dispatch
        this.closeModal();
    },

    /**
     * Get provider display name
     * @param {string} provider - Provider identifier
     * @returns {string} - Display name
     */
    getProviderName(provider) {
        const names = {
            'claude': 'Claude 3.5 Sonnet',
            'gpt4': 'GPT-4 Turbo',
            'gemini': 'Gemini 2.0 Flash'
        };
        return names[provider] || provider;
    },

    /**
     * Get provider context window
     * @param {string} provider - Provider identifier
     * @returns {string} - Context window description
     */
    getProviderContext(provider) {
        const contexts = {
            'claude': '200K context window',
            'gpt4': '128K context window',
            'gemini': '1M context window'
        };
        return contexts[provider] || 'Unknown';
    }
}));
});

/**
 * Helper function to open the AI modal
 * Can be called from other scripts
 */
function openAIModal() {
    // Dispatch event to trigger modal opening
    document.dispatchEvent(new CustomEvent('open-ai-modal'));
}

/**
 * Helper function to close the AI modal
 * Can be called from other scripts
 */
function closeAIModal() {
    const modal = document.querySelector('[x-data="aiModal()"]');
    if (modal && modal.__x) {
        modal.__x.isOpen = false;
    }
}
