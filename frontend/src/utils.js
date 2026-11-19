export const greeting = () => {
    const h = new Date().getHours();
    return h < 12 ? 'Good morning' : h < 17 ? 'Good afternoon' : 'Good evening';
};

export const timeAgo = (iso) => {
    const s = (Date.now() - new Date(iso).getTime()) / 1000;
    if (s < 60) return 'just now';
    if (s < 3600) return `${Math.floor(s / 60)} min ago`;
    if (s < 86400) return `${Math.floor(s / 3600)} h ago`;
    const days = Math.floor(s / 86400);
    return days === 1 ? 'yesterday' : `${days} days ago`;
};

export const dateLabel = (iso) =>
    new Date(iso).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });

export const initial = (s = '') => s.trim().charAt(0).toUpperCase() || '?';

// Matches the media_source_type enum in the DDL
export const SOURCE_LABEL = {
    chat_export: 'Chat export',
    call_recording: 'Call recording',
    voice_note: 'Voice note',
    letter_note: 'Letter / note',
    video: 'Video',
};

// Only sent after the user ticks the consent box
export const UPLOAD_CONSENT = {
    owns_data_rights: true,
    acknowledges_ai_not_real_person: true,
};