import {API_BASE} from './config.js';
import {currentState, DOM} from './state.js';
import {
    extractAndRenderGroups,
    renderGroupAbsences,
    renderRoomReservations,
    renderSchedule,
    renderSubstitutions,
    updateClock,
    updateTitles
} from './render.js';

export async function fetchGroupAbsences() {
    try {
        const res = await fetch(`${API_BASE}/group_absences/get_all`);
        if (res.ok) {
            currentState.groupAbsencesData = await res.json();
            renderGroupAbsences();
        }
    } catch (e) {
        console.error("Group absences fetch error", e);
    }
}

export async function fetchRoomReservations() {
    try {
        const res = await fetch(`${API_BASE}/room_reservations/get_all`);
        if (res.ok) {
            currentState.roomReservationsData = await res.json();
            renderRoomReservations();
            if (currentState.type === 'room') renderSchedule();
        }
    } catch (e) {
        console.error("Room reservations fetch error", e);
    }
}

export async function fetchScheduleData(type, id, showLoading = false, showError = true) {
    if(showLoading && DOM.overlay) DOM.overlay.style.display = 'flex';
    
    try {
        const targetDate = new Date();
        const currentDay = targetDate.getDay();
        
        if (currentDay === 5) targetDate.setDate(targetDate.getDate() + 3);
        else if (currentDay === 6) targetDate.setDate(targetDate.getDate() + 2);
        else if (currentDay === 0) targetDate.setDate(targetDate.getDate() + 1);
        
        const isoDate = targetDate.toISOString().split('T')[0];
        
        const [resSchedule, resSubstitutions] = await Promise.all([
            fetch(`${API_BASE}/timetable/week?entity_type=${type}&entity_id=${id}&date=${isoDate}`),
            fetch(`${API_BASE}/substitutions/week?date=${isoDate}`)
        ]);
        
        if (!resSchedule.ok || !resSubstitutions.ok) throw new Error('API Request failed');
        
        currentState.data = await resSchedule.json();
        currentState.substitutionsData = await resSubstitutions.json();
        
        // Clear substitution data only for already-past weekdays.
        // If a lesson has a sub_date that is today or in the future, keep it regardless of day_of_week.
        const realToday = new Date().getDay();
        const todayWeekday = (realToday === 0 || realToday === 6) ? -1 : realToday - 1;
        const todayMidnight = new Date();
        todayMidnight.setHours(0, 0, 0, 0);
        currentState.data.forEach(l => {
            if (todayWeekday >= 0 && l.day_of_week < todayWeekday) {
                if (l.sub_date) {
                    const subDate = new Date(l.sub_date);
                    subDate.setHours(0, 0, 0, 0);
                    if (subDate >= todayMidnight) return;
                }
                l.is_canceled = false;
                l.sub_subject_name = null;
                l.sub_teacher_id = null;
                l.sub_teacher_initials = null;
                l.sub_teacher_full_name = null;
                l.sub_room_short = null;
                l.sub_room_full = null;
            }
        });
        
        updateTitles(type, id);
        extractAndRenderGroups(type);
        renderSchedule();
        renderSubstitutions();
        renderRoomReservations();
        
    } catch (e) {
        console.error(e);
        if (showError && DOM.scheduleBody)
            DOM.scheduleBody.innerHTML = '<tr><td colspan="7" style="text-align:center; color: var(--danger);">Błąd ładowania danych</td></tr>';
    } finally {
        if(showLoading && DOM.overlay) DOM.overlay.style.display = 'none';
        updateClock();
    }
}