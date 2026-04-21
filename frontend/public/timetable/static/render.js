import {DAY_NAMES, MONTH_NAMES} from './config.js';
import {appData, BELLS, colorsEnabled, currentState, DOM, TODAY_TYPE, TOMORROW_TYPE} from './state.js';
import {formatMinSec, getSeconds, subjectColor} from './utils.js';
import {updateDefaultButtonVisibility} from './main.js';

export function startClock() {
    updateClock(); // Initial clock update
    setInterval(updateClock, 1000); // Update every second
}

export function updateClock() {
    const now = new Date();
    const dayOfWeek = now.getDay(); // Sunday=0, Monday=1...
    const dayIndex = dayOfWeek === 0 ? 6 : dayOfWeek - 1; // Map Sunday to 6
    
    const DATE_DAY_NAMES = ["Poniedziałek", "Wtorek", "Środa", "Czwartek", "Piątek", "Sobota", "Niedziela"]; // Polish day names
    
    if (DOM.currentDateDisplay) {
        DOM.currentDateDisplay.textContent = `${DATE_DAY_NAMES[dayIndex]}, ${now.getDate()} ${MONTH_NAMES[now.getMonth()]} ${now.getFullYear()}`;
    }
    const currentTotalSeconds = now.getHours() * 3600 + now.getMinutes() * 60 + now.getSeconds();
    
    let timeStatus = "Loading data...";
    let activeLessonNum = -1;
    let nextLessonNum = -1;

    document.querySelectorAll('.current-lesson').forEach(el => el.classList.remove('current-lesson'));
    document.querySelectorAll('.current-day').forEach(el => el.classList.remove('current-day'));
    document.querySelectorAll('.break-after').forEach(el => el.classList.remove('break-after'));
    
    if (Object.keys(BELLS).length > 0) {
        if (dayIndex < 5) { // Only weekdays
            if (DOM.separator) DOM.separator.style.display = 'inline';
            
            const firstStart = getSeconds(BELLS[0].start); // First lesson start
            const lastEnd = getSeconds(BELLS[10].end); // Last lesson end

            if (currentTotalSeconds < firstStart) {
                const diff = firstStart - currentTotalSeconds;
                timeStatus = `Do rozpoczęcia zajęć: ${formatMinSec(diff)}`; // Before lessons
            } else if (currentTotalSeconds >= lastEnd) {
                timeStatus = " Lekcje się już skończyły"; // After all lessons
            } else {
                for (const [lessonStr, times] of Object.entries(BELLS)) {
                    const startSec = getSeconds(times.start);
                    const endSec = getSeconds(times.end);
                    const lessonNum = parseInt(lessonStr);

                    if (currentTotalSeconds >= startSec && currentTotalSeconds < endSec) {
                        activeLessonNum = lessonNum; // Current lesson
                        const diff = endSec - currentTotalSeconds;
                        timeStatus = ` Do końca ${activeLessonNum} lekcji pozostało: ${formatMinSec(diff)}`;
                        break;
                    } else if (currentTotalSeconds < startSec && nextLessonNum === -1) { // School break
                        nextLessonNum = lessonNum; // Next lesson
                        const diff = startSec - currentTotalSeconds;
                        timeStatus = `Początek lekcji ${nextLessonNum} za: ${formatMinSec(diff)}`;
                    }
                }
            }
        } else {
            timeStatus = ""; // Weekend
            if (DOM.separator) DOM.separator.style.display = 'none';
        }

        if (activeLessonNum !== -1 && dayIndex < 5) {
            const row = document.getElementById(`row-lesson-${activeLessonNum}`); // Highlight current lesson row
            if (row) row.classList.add('current-lesson');
        } else if (activeLessonNum === -1 && nextLessonNum !== -1 && dayIndex < 5) {
            const prevLessonNum = nextLessonNum - 1;
            const prevRow = document.getElementById(`row-lesson-${prevLessonNum}`); // Highlight break after previous lesson
            if (prevRow) prevRow.classList.add('break-after');
        }
        
        if (dayIndex < 5) {
            document.querySelectorAll(`[data-day="${dayOfWeek - 1}"]`).forEach(el => el.classList.add('current-day')); // Highlight current day
        }
    }
    
    if (DOM.countdown) {
        DOM.countdown.textContent = timeStatus;
    }

    if (DOM.shortenInfo) {
        const alerts = [];
        if (TODAY_TYPE === 'shorten') {
            alerts.push("<span class='shorten-alert'>Dzisiaj obowiązują skrócone lekcje.</span>");
        } else if (TODAY_TYPE === 'canceled') {
            alerts.push("<span class='canceled-alert'>Dzisiaj lekcje są odwołane.</span>");
        }
        if (TOMORROW_TYPE === 'shorten') {
            alerts.push("<span class='shorten-alert'>Jutro obowiązują skrócone lekcje.</span>");
        } else if (TOMORROW_TYPE === 'canceled') {
            alerts.push("<span class='canceled-alert'>Jutro lekcje są odwołane.</span>");
        }
        let shortenText = alerts.join('<br>');
        DOM.shortenInfo.innerHTML = shortenText;
        DOM.shortenInfo.style.display = shortenText ? 'block' : 'none';
    }
}

export function updateTitles(type, id) {
    let titleText = "";
    const targetId = parseInt(id);
    let documentTitle = "Plan lekcji - Zorza";

    if (type === 'class' && DOM.classSelect) { // Class timetable
        const opt = DOM.classSelect.options[DOM.classSelect.selectedIndex];
        if (opt?.value) titleText = `Klasa ${opt.text}`;
        documentTitle = `Plan lekcji - ${titleText} - Zorza`;
    } else if (type === 'teacher') { // Teacher timetable
        const teacher = appData.teachers.find(t => t.id === targetId);
        if (teacher) titleText = `${teacher.first_name} ${teacher.second_name}`;
        documentTitle = `Plan lekcji - ${titleText} - Zorza`;
    } else if (type === 'room') { // Room timetable
        const room = appData.rooms.find(r => r.id === targetId);
        if (room) titleText = `Sala ${room.name}`;
        documentTitle = `Plan lekcji - Sala ${room?.short_name} - Zorza`;
    } else if (type === 'group') { // Group timetable
        const group = currentState.data.find(l => l.group_id === targetId);
        if (group) {
            titleText = `Grupa ${group.group_name}`;
            const classIds = group.class_ids;
            if (classIds && classIds.length === 1) {
                const groupLink = `<a href="/timetable/class/${classIds[0].id}" class="entity-link-big">${classIds[0].name}</a>`;
                titleText += ` (Klasa ${groupLink})`;
            } else if (classIds && classIds.length > 1) {
                titleText += ` (Klasy `;
                classIds.forEach(c => {
                    const classLink = `<a href="/timetable/class/${c.id}" class="entity-link-big">${c.name}</a>`;
                    titleText += classLink + ', ';
                });
                titleText = titleText.replace(/,\s*$/, "").trim();
                titleText += ')';
            }
        }
        documentTitle = `Plan lekcji - ${titleText} - Zorza`;
    }
    
    document.title = documentTitle;

    if (DOM.scheduleSubtitle) {
        DOM.scheduleSubtitle.innerHTML = titleText || 'Wybierz plan z menu';
    }
}

export function extractAndRenderGroups(type) {
    if (type !== 'class') { // Only for class view
        if (DOM.filtersContainer) DOM.filtersContainer.style.display = 'none';
        return;
    }

    const rawGroups = new Map(); // group_id -> group_name
    currentState.data.forEach(l => {
        if (!rawGroups.has(l.group_id)) {
            rawGroups.set(l.group_id, l.group_name);
        }
    });

    const sortedEntries = Array.from(rawGroups.entries()).sort((a, b) => 
        a[1].localeCompare(b[1], undefined, { sensitivity: 'base' }) // Sort by group name
    );
    const uniqueGroups = new Map(sortedEntries);

    if (uniqueGroups.size <= 1) { // Hide filter if only one group
        if (DOM.filtersContainer) DOM.filtersContainer.style.display = 'none';
        currentState.selectedGroups = new Set([...uniqueGroups.keys()]);
        return;
    }

    if (DOM.filtersContainer) DOM.filtersContainer.style.display = 'block';
    if (DOM.groupCheckboxes) DOM.groupCheckboxes.innerHTML = '';
    
    const urlParams = new URLSearchParams(window.location.search);
    const groupsParam = urlParams.get('groups'); // Get groups from URL (e.g. ?groups=1,3)

    if (groupsParam && currentState.selectedGroups.size === 0) {
        const urlGroups = groupsParam.split(',').map(Number);
        urlGroups.forEach(id => {
            if (uniqueGroups.has(id)) currentState.selectedGroups.add(id);
        });
    } else if (currentState.selectedGroups.size === 0) {
        uniqueGroups.forEach((name, id) => currentState.selectedGroups.add(id));
    }

    if (DOM.groupCheckboxes) { // Render group checkboxes
        uniqueGroups.forEach((name, id) => {
            const label = document.createElement('label');
            label.className = 'checkbox-item';
            
            const cb = document.createElement('input');
            cb.type = 'checkbox';
            cb.value = id;
            cb.checked = currentState.selectedGroups.has(id);
            
            cb.addEventListener('change', (e) => { // Select/deselect group and update URL
                if (e.target.checked) currentState.selectedGroups.add(id);
                else currentState.selectedGroups.delete(id);
                
                const url = new URL(window.location);
                const params = new URLSearchParams(url.search);
                
                if (currentState.selectedGroups.size === uniqueGroups.size || currentState.selectedGroups.size === 0) { // All groups or none selected: remove filter
                    params.delete('groups');
                } else { 
                    const groupsString = Array.from(currentState.selectedGroups).sort((a, b) => a - b).join(',');
                    params.set('groups', groupsString);
                }
                
                const searchString = params.toString().replace(/%2C/g, ',');
                const newUrl = url.origin + url.pathname + (searchString ? '?' + searchString : '');
                window.history.replaceState({}, '', newUrl);
                
                updateDefaultButtonVisibility();
                renderSchedule();
            });

            const span = document.createElement('span');
            span.textContent = name;
            
            label.appendChild(cb);
            label.appendChild(span);
            DOM.groupCheckboxes.appendChild(label);
        });
    }
}

export function renderSchedule() {
    if (!DOM.scheduleBody) return;

    const referenceDate = new Date(); 
    referenceDate.setHours(0, 0, 0, 0); // Midnight today
    
    const dayOfWeek = referenceDate.getDay() === 0 ? 6 : referenceDate.getDay() - 1; // 0=Monday
    
    const todayStart = new Date(referenceDate);
    todayStart.setDate(referenceDate.getDate()); // Start of today
    
    const nextWeekEnd = new Date(todayStart);
    nextWeekEnd.setDate(todayStart.getDate() + 6); // Show substitutions in timetable for the next 7 days. Otherwise, they will overlap
    nextWeekEnd.setHours(23, 59, 59, 999); // End of last day

    const filteredData = currentState.data.filter(l => {
        const isGroupSelected = currentState.type !== 'class' || currentState.selectedGroups.has(l.group_id); // Filter by group
        if (!isGroupSelected) return false;

        if (l.sub_date) {
            const d = new Date(l.sub_date);
            return d >= todayStart && d <= nextWeekEnd; // Only show relevant substitutions
        }
        return true;
    });

    const grid = {}; // grid[lesson_number][day_of_week] = [lessons]
    for (let i = 0; i <= 10; i++) {
        grid[i] = { 0: [], 1: [], 2: [], 3: [], 4: [] }; // Weekdays 0-4 (Mon-Fri)
    }

    filteredData.forEach(l => {
        if (grid[l.lesson_number] && grid[l.lesson_number][l.day_of_week]) {
            grid[l.lesson_number][l.day_of_week].push(l); // Place lesson in grid
        }
    });

    if (currentState.type === 'teacher' || currentState.type === 'room') { // Special handling for teacher/room
        const currentId = parseInt(currentState.id);

        const absentGroupKeys = new Set(); // Tracks absent groups
        if (currentState.group_absences || currentState.groupAbsencesData) {
            const absences = currentState.groupAbsencesData || currentState.group_absences;
            absences.forEach(abs => {
                const d = new Date(abs.date);
                d.setHours(0, 0, 0, 0);
                if (d < todayStart || d > nextWeekEnd) return;

                const dayIdx = d.getDay() === 0 ? 6 : d.getDay() - 1;
                if (dayIdx > 4) return;

                // Expand whole-class absences to cover all sibling groups in the same class
                const affectedGroupIds = new Set([abs.group_id]);
                const absentGroup = appData.groups.find(g => g.id === abs.group_id);
                if (absentGroup && absentGroup.name.includes('Cała')) {
                    const parentClass = appData.classes.find(c => c.group_ids && c.group_ids.includes(abs.group_id));
                    if (parentClass) {
                        parentClass.group_ids.forEach(gid => affectedGroupIds.add(gid));
                    }
                }

                for (let ln = abs.from_lesson_id; ln <= abs.to_lesson_id; ln++) {
                    affectedGroupIds.forEach(gid => absentGroupKeys.add(`${gid}-${dayIdx}-${ln}`)); // Mark group absent for lesson
                }
            });
        }

        /* Fake substitutions are needed to display lessons in a teacher's or room's timetable
        when they are covering for someone else (or moved to a different room).
        Since the base timetable data only contains their regular scheduled lessons, 
        we create these mock lesson objects from substitution records so the grid 
        rendering logic can display them seamlessly as part of their schedule. */
        const makeFakeSub = (sub) => ({ // Create fake substitution object
            is_fake_sub: true,
            lesson_number: sub.lesson_number,
            day_of_week: sub.day_of_week,
            subject_short: sub.sub_subject_name || sub.subject_short,
            group_name: sub.group_name || "",
            group_id: sub.group_id,
            class_ids: sub.class_ids || [],
            teacher_id: sub.sub_teacher_id,
            teacher_initials: sub.sub_teacher_initials || '',
            teacher_full_name: sub.sub_teacher_full_name || '',
            room_id: sub.sub_room_id || sub.room_id,
            room_short: sub.sub_room_short || sub.room_short || '',
            room_full: sub.sub_room_full || sub.room_full || ''
        });

        const isMySubFn = (s) =>
            (currentState.type === 'teacher' && s.sub_teacher_id === currentId) ||
            (currentState.type === 'room' && (s.sub_room_id === currentId || (!s.sub_room_id && s.room_id === currentId))); // Is this my substitution?

        
        // Iterate over the timetable grid to replace canceled lessons with the corresponding fake substitution data for the current teacher or room.
        // Group-absent lessons are kept as struck-through; any covering substitution is added separately by the loop below.
        for (let i = 0; i <= 10; i++) {
            for (let day = 0; day <= 4; day++) {
                const cell = grid[i][day];
                for (let idx = 0; idx < cell.length; idx++) {
                    const lesson = cell[idx];
                    if (lesson.is_fake_sub) continue; // Skip if already fake
                    if (absentGroupKeys.has(`${lesson.group_id}-${day}-${i}`)) lesson.is_group_absent = true; // Mark absent
                    if (lesson.is_canceled) { // Only substitute-canceled lessons are replaced by a fake sub
                        const sub = currentState.substitutionsData.find(s => {
                            if (s.is_canceled || !s.sub_subject_name || s.lesson_number !== i || s.day_of_week !== day || !isMySubFn(s)) return false;
                            if (s.sub_date) {
                                const sd = new Date(s.sub_date);
                                if (sd < todayStart || sd > nextWeekEnd) return false;
                            }
                            return true;
                        });
                        if (sub) cell[idx] = makeFakeSub(sub); // Replace with fake sub
                    }
                }
            }
        }

        currentState.substitutionsData.forEach(sub => { // Add extra substitutions
            if (sub.is_canceled || !sub.sub_subject_name || sub.day_of_week < 0 || sub.day_of_week > 4) return;
            if (sub.sub_date) {
                const sd = new Date(sub.sub_date);
                if (sd < todayStart || sd > nextWeekEnd) return;
            }
            if (isMySubFn(sub) && grid[sub.lesson_number] && grid[sub.lesson_number][sub.day_of_week] !== undefined) {
                const cell = grid[sub.lesson_number][sub.day_of_week];
                if (!cell.some(l => l.group_id === sub.group_id)) {
                    cell.push(makeFakeSub(sub));
                }
            }
        });
    }

    const reservationMap = {}; // room reservation lookup
    if (currentState.type === 'room' && currentState.roomReservationsData) {
        const currentRoomId = parseInt(currentState.id);
        currentState.roomReservationsData.forEach(res => {
            if (res.room_id !== currentRoomId) return;
            const d = new Date(res.date);
            if (d < todayStart || d > nextWeekEnd) return;
            const dayIndex = d.getDay() === 0 ? 6 : d.getDay() - 1;
            if (dayIndex >= 0 && dayIndex <= 4) reservationMap[`${res.lesson_number}-${dayIndex}`] = res;
        });
    }

    const timeClass = TODAY_TYPE === 'shorten' ? 'is-shortened' : TODAY_TYPE === 'canceled' ? 'is-canceled' : '';
    const fullTimeClass = `col-time ${timeClass}`.trim(); // Add class for shortened/canceled

    const pendingUpdates = []; // Batch DOM updates

    for (let i = 0; i <= 10; i++) { // For each lesson row
        let tr = document.getElementById(`row-lesson-${i}`);
        if (!tr) {
            tr = document.createElement('tr');
            tr.id = `row-lesson-${i}`;
            for (let c = 0; c < 7; c++) tr.appendChild(document.createElement('td'));
            DOM.scheduleBody.appendChild(tr);
        }

        const lessonTime = BELLS[i] ? BELLS[i].start + ' - ' + BELLS[i].end : '';

        if (tr.cells[0].textContent !== i.toString())
            pendingUpdates.push(() => { tr.cells[0].className = 'col-nr'; tr.cells[0].textContent = i; });

        if (tr.cells[1].textContent !== lessonTime || tr.cells[1].className !== fullTimeClass)
            pendingUpdates.push(() => { tr.cells[1].className = fullTimeClass; tr.cells[1].innerHTML = `<span class="time-text">${lessonTime}</span>`; });

        for (let day = 0; day <= 4; day++) { // For each weekday cell
            const td = tr.cells[day + 2];

            const lessonsInCell = grid[i][day];
            if (lessonsInCell.length > 1)
                lessonsInCell.sort((a, b) => (a.group_id || 0) - (b.group_id || 0));

            let newContent = renderCellContent(lessonsInCell);
            if (!newContent) {
                const reservation = reservationMap[`${i}-${day}`];
                if (reservation) newContent = renderReservationCell(reservation);
            }

            const curContent = td.innerHTML;
            const curDay = td.getAttribute('data-day');
            if (curContent !== newContent)
                pendingUpdates.push(() => { td.innerHTML = newContent; });
            if (curDay !== day.toString())
                pendingUpdates.push(() => { td.setAttribute('data-day', day); td.setAttribute('data-day-name', DAY_NAMES[day]); });
        }
    }

    pendingUpdates.forEach(fn => fn());
    updateSubjectColorsStyle();
}

export function updateSubjectColorsStyle() {
    let styleEl = document.getElementById('subject-colors-style');
    if (!colorsEnabled) {
        if (styleEl) styleEl.textContent = '';
        return;
    }
    if (!styleEl) {
        styleEl = document.createElement('style');
        styleEl.id = 'subject-colors-style';
        document.head.appendChild(styleEl);
    }
    const subjects = new Set();
    currentState.data.forEach(l => { if (l.subject_short) subjects.add(l.subject_short); });
    let css = '';
    subjects.forEach(short => {
        const color = subjectColor(short);
        css += `[data-sub="${short.replace(/"/g, '\\"')}"] { color: ${color} }\n`;
    });
    styleEl.textContent = css;
}

function renderReservationCell(reservation) {
    return `
        <div class="lesson-cell reservation-cell">
            <div class="reservation-teacher-name">${reservation.teacher_full_name || reservation.teacher_initials}</div>
        </div>
    `;
}

export function renderCellContent(lessons) {
    if (lessons.length === 0) return '';
    return lessons.map(lesson => { // Render each lesson cell
        const currentId = parseInt(currentState.id);
        const isClassOrGroup = currentState.type === 'class' || currentState.type === 'group';
        const isRoom = currentState.type === 'room';

        // Group name and href
        let groupNameStr = lesson.group_name || '';
        let groupHref = '';
        const origGroupName = lesson.group_name || '';
        const isWholeClass = origGroupName.includes('Cała') && lesson.class_ids && lesson.class_ids.length === 1; // Expected class names like "1C Cała klasa"
        if (isWholeClass) {
            groupNameStr = lesson.class_ids[0].name;
            groupHref = `/timetable/class/${lesson.class_ids[0].id}`;
        } else if (lesson.group_id) {
            groupHref = `/timetable/group/${lesson.group_id}`;
        }

        // In teacher/room view, sub-groups (not whole-class) show group name above subject in center column
        const showGroupAbove = !isClassOrGroup && !isWholeClass;

        // Builds an <a> or plain text span with the given extra class.
        // Pass title=null to omit the title attribute (used for group links).
        const createEntityLink = (url, extraClass, titleText, linkText) => {
            if (!linkText) return '';
            const cssClass = extraClass ? `entity-link ${extraClass}` : 'entity-link';
            const titleAttribute = titleText !== null ? ` title="${titleText}"` : '';
            if (url) return `<a href="${url}" class="${cssClass}"${titleAttribute}>${linkText}</a>`;
            return extraClass ? `<span class="${extraClass}">${linkText}</span>` : linkText;
        };

        const createGroupLink = (extraClass) => createEntityLink(groupHref, extraClass, null, groupNameStr);

        const teacherUrl      = `/timetable/teacher/${lesson.teacher_id}`;
        const teacherFullName = lesson.teacher_full_name || '';
        const teacherInitials = lesson.teacher_initials || '';
        const createTeacherLink = (extraClass) => createEntityLink(teacherUrl, extraClass, teacherFullName, teacherInitials);

        const roomUrl       = lesson.room_id ? `/timetable/room/${lesson.room_id}` : '';
        const roomFullName  = lesson.room_full || '';
        const roomShortName = lesson.room_short || '';
        const createRoomLink  = (extraClass) => createEntityLink(roomUrl, extraClass, roomFullName, roomShortName);

        const subTeacherUrl      = lesson.sub_teacher_id ? `/timetable/teacher/${lesson.sub_teacher_id}` : '';
        const subTeacherFullName = lesson.sub_teacher_full_name || '';
        const subTeacherInitials = lesson.sub_teacher_initials || '';
        const createSubTeacherLink = (extraClass) => createEntityLink(subTeacherUrl, extraClass, subTeacherFullName, subTeacherInitials);

        const subRoomUrl       = lesson.sub_room_id ? `/timetable/room/${lesson.sub_room_id}` : '';
        const subRoomFullName  = lesson.sub_room_full || '';
        const subRoomShortName = lesson.sub_room_short || '';
        const createSubRoomLink  = (extraClass) => createEntityLink(subRoomUrl, extraClass, subRoomFullName, subRoomShortName);

        const buildLessonCell = (leftColumnHtml, centerColumnHtml, rightColumnHtml, extraClasses = '') =>
            `<div class="lesson-cell${extraClasses}"><div class="lc-l">${leftColumnHtml}</div><div class="lc-c">${centerColumnHtml}</div><div class="lc-r">${rightColumnHtml}</div></div>`;

        // Group-top layout: empty left column, group name above subject in center (grid-based centering)
        const buildGroupTopCell = (subjectContentHtml, rightColumnHtml, extraClasses = '', groupLinkClass = 'group-above-link') =>
            `<div class="lesson-cell lesson-cell--group-top${extraClasses}"><div class="lc-l"></div><div class="lc-c">${createGroupLink(groupLinkClass)}${subjectContentHtml}</div><div class="lc-r">${rightColumnHtml}</div></div>`;

        // Fake substitution: this teacher/room is covering someone else's slot
        if (lesson.is_fake_sub) {
            const subjectContentHtml = `<span class="sub-meta" title="${lesson.subject_name || ''}">${lesson.subject_short}</span>`;
            const rightColumnHtml = isRoom ? createTeacherLink('sub-meta') : createRoomLink('sub-meta');
            
            if (showGroupAbove) return buildGroupTopCell(subjectContentHtml, rightColumnHtml, ' fake-sub-cell');
            
            const leftColumnHtml = isClassOrGroup ? createTeacherLink('sub-meta') : createGroupLink('sub-meta');
            return buildLessonCell(leftColumnHtml, subjectContentHtml, rightColumnHtml, ' fake-sub-cell');
        }

        const isTeacherAbsent = currentState.type === 'teacher' && !!lesson.sub_subject_name && lesson.sub_teacher_id !== currentId;
        const isRoomMoved     = isRoom && !!lesson.sub_subject_name && !!(lesson.sub_room_id && lesson.sub_room_id !== currentId);

        // Canceled / teacher absent / room moved: cross out all three elements
        if (lesson.is_canceled || lesson.is_group_absent || isTeacherAbsent || isRoomMoved) {
            const subjectContentHtml = `<span class="canceled-text" title="${lesson.subject_name || ''}">${lesson.subject_short}</span>`;
            const rightColumnHtml = isRoom ? createTeacherLink('canceled-text') : createRoomLink('canceled-text');

            if (showGroupAbove) return buildGroupTopCell(subjectContentHtml, rightColumnHtml, '', 'group-above-link canceled-text');

            const leftColumnHtml = isClassOrGroup ? createTeacherLink('canceled-text') : createGroupLink('canceled-text');
            return buildLessonCell(leftColumnHtml, subjectContentHtml, rightColumnHtml);
        }

        // Substitution: highlight everything; show old→new for what actually changed
        if (lesson.sub_subject_name) {
            const isTeacherChanged = !!(lesson.sub_teacher_id && lesson.sub_teacher_id !== lesson.teacher_id);
            const isSubjectChanged = lesson.sub_subject_name !== lesson.subject_short;
            const isRoomActuallyChanged = !!(lesson.sub_room_id && lesson.sub_room_id !== lesson.room_id);

            // Center column (subject)
            const centerColumnHtml = isSubjectChanged
                ? `<span class="canceled-text" title="${lesson.subject_name || ''}">${lesson.subject_short}</span><span class="sub-text" title="${lesson.sub_subject_name || ''}">${lesson.sub_subject_name}</span>`
                : `<span class="sub-meta" title="${lesson.subject_name || ''}">${lesson.subject_short}</span>`;

            // Right column
            let rightColumnHtml;
            if (isRoom) {
                rightColumnHtml = isTeacherChanged
                    ? createTeacherLink('canceled-text') + createSubTeacherLink('sub-meta')
                    : createTeacherLink('sub-meta');
            } else {
                rightColumnHtml = isRoomActuallyChanged
                    ? createRoomLink('canceled-text') + createSubRoomLink('sub-meta')
                    : createRoomLink('sub-meta');
            }

            if (showGroupAbove) return buildGroupTopCell(centerColumnHtml, rightColumnHtml);

            // Left column (class/group view: teacher; teacher/room view: group — whole class only here)
            let leftColumnHtml;
            if (isClassOrGroup) {
                leftColumnHtml = isTeacherChanged
                    ? createTeacherLink('canceled-text') + createSubTeacherLink('sub-meta')
                    : createTeacherLink('sub-meta');
            } else {
                leftColumnHtml = createGroupLink('sub-meta');
            }

            return buildLessonCell(leftColumnHtml, centerColumnHtml, rightColumnHtml);
        }

        // Normal lesson (no substitution)
        const subjectDataAttribute = ` data-sub="${lesson.subject_short}"`;
        
        if (showGroupAbove) {
            const rightColumnHtml = isRoom ? createTeacherLink('') : createRoomLink('');
            return buildGroupTopCell(`<span${subjectDataAttribute} title="${lesson.subject_name || ''}">${lesson.subject_short}</span>`, rightColumnHtml);
        }
        
        const leftColumnHtml = isClassOrGroup ? createTeacherLink('') : createGroupLink('');
        const centerColumnHtml = `<span${subjectDataAttribute} title="${lesson.subject_name || ''}">${lesson.subject_short}</span>`;
        const rightColumnHtml = isRoom ? createTeacherLink('') : createRoomLink('');
        
        return buildLessonCell(leftColumnHtml, centerColumnHtml, rightColumnHtml);
    }).join('');
}

export function renderSubstitutions() {
    if (!DOM.substitutionsContainer || !DOM.substitutionsSection) return;
    DOM.substitutionsContainer.innerHTML = '';

    const uniqueSubKeys = new Set(); // Track unique substitutions
    const filteredSubstitutions = []; // Store filtered substitutions

    currentState.substitutionsData.forEach(sub => {
        if (!sub.is_canceled && !sub.sub_subject_name) return; // Only real substitutions
        
        const key = `${sub.day_of_week}-${sub.lesson_number}-${sub.group_id}`; // Unique by day/lesson/group
        if (!uniqueSubKeys.has(key)) {
            uniqueSubKeys.add(key);
            filteredSubstitutions.push(sub);
        }
    });

    if(filteredSubstitutions.length === 0) {
        DOM.substitutionsSection.style.display = 'none'; // Hide if none
        return;
    }

    DOM.substitutionsSection.style.display = 'block';
    const grouped = {}; // Group by date and teacher

    filteredSubstitutions.forEach(substitution => {
        let d;

        if (substitution.sub_date) {
            d = new Date(substitution.sub_date); // Use provided date
        } else {
            d = new Date();
            const currentDay = d.getDay();
            const currentWDay = currentDay === 0 ? 6 : currentDay - 1;
        
            let diff = substitution.day_of_week - currentWDay;
            
            if (currentWDay >= 4 && substitution.day_of_week === 0) {
                diff = (7 - currentWDay); // Handle Monday after weekend
            }
        
            d.setDate(d.getDate() + diff); // Calculate correct date
        }

        const dayName = DAY_NAMES[substitution.day_of_week];
        const dateStr = `${d.getDate()} ${MONTH_NAMES[d.getMonth()]} (${dayName})`;
        const teacherName = substitution.teacher_full_name || substitution.teacher_initials || '';
        
        const teacher = `<a href="/timetable/teacher/${substitution.teacher_id}" class="entity-link-substitution" title="${substitution.teacher_full_name || ''}">${teacherName}</a>`;
        const key = `${dateStr} – ${teacher}`; // Group key

        if(!grouped[key]) grouped[key] = [];
        grouped[key].push(substitution);
    });

    for(const key in grouped) { // Render each group card
        const card = document.createElement('div');
        card.className = 'sub-card';
        card.innerHTML = `<div class="sub-card-header">${key}</div>`;

        const table = document.createElement('table');
        table.className = 'sub-table';
        const currentId = parseInt(currentState.id);

        table.innerHTML = `
            <thead><tr><th>Nr</th><th>Godz.</th><th>Zastępca</th><th>Grupa</th><th>Sala</th></tr></thead>
            <tbody>
                ${grouped[key].sort((a,b) => a.lesson_number - b.lesson_number).map(substitution => {
                    let isHighlighted = false;
                    if (currentState.type === 'class') {
                        isHighlighted = currentState.selectedGroups && currentState.selectedGroups.has(substitution.group_id); // Highlight selected group
                    } else if (currentState.type === 'group') {
                        isHighlighted = substitution.group_id === currentId;
                    } else if (currentState.type === 'teacher') {
                        // Highlight only when this teacher is the substitute
                        isHighlighted = !substitution.is_canceled && substitution.sub_teacher_id === currentId;
                    }
                    const rowClass = isHighlighted ? 'class="highlight-group"' : '';
                    
                    const subTeacherId = substitution.sub_teacher_id;
                    const subTeacherName = substitution.sub_teacher_full_name || substitution.sub_teacher_initials || '';
                    const substitute = substitution.is_canceled ? '<span class="canceled-label">odwołane</span>' : (subTeacherId ? `<a href="/timetable/teacher/${subTeacherId}" class="entity-link-substitution" title="${substitution.sub_teacher_full_name || ''}">${subTeacherName}</a>` : subTeacherName);
                    
                    const roomId = substitution.is_canceled ? substitution.room_id : (substitution.sub_room_id || substitution.room_id);
                    const roomName = substitution.is_canceled ? (substitution.room_short || '') : (substitution.sub_room_short || substitution.room_short || '');
                    const roomLink = roomId ? `<a href="/timetable/room/${roomId}" class="entity-link-substitution">${roomName}</a>` : roomName;
                    
                    const groupId = substitution.group_id;
                    const groupName = substitution.group_name || '';
                    const groupLink = groupId ? `<a href="/timetable/group/${groupId}" class="entity-link-substitution">${groupName}</a>` : groupName;

                    return `<tr ${rowClass}><td style="font-weight: 500;">${substitution.lesson_number}</td><td>${BELLS[substitution.lesson_number] ? BELLS[substitution.lesson_number].start + '–' + BELLS[substitution.lesson_number].end : ''}</td><td>${substitute}</td><td>${groupLink}</td><td>${roomLink}</td></tr>`;
                }).join('')}
            </tbody>
        `; // Render table rows
        card.appendChild(table);
        DOM.substitutionsContainer.appendChild(card);
    }
}

export function renderGroupAbsences() {
    if (!DOM.groupAbsencesContainer || !DOM.groupAbsencesSection || !currentState.groupAbsencesData || currentState.groupAbsencesData.length === 0) {
        if(DOM.groupAbsencesSection) DOM.groupAbsencesSection.style.display = 'none'; // Hide if no absences
        return;
    }
    DOM.groupAbsencesSection.style.display = 'block';
    DOM.groupAbsencesContainer.innerHTML = '';

    const grouped = {}; // Group absences by date
    currentState.groupAbsencesData.forEach(abs => {
        const d = new Date(abs.date);
        const dayIndex = d.getDay() === 0 ? 6 : d.getDay() - 1;
        const dayName = DAY_NAMES[dayIndex] || "";
        const dateStr = `${d.getDate()} ${MONTH_NAMES[d.getMonth()]} (${dayName})`;
        if (!grouped[dateStr]) grouped[dateStr] = [];
        grouped[dateStr].push(abs);
    });

    for (const key in grouped) { // Render each absence card
        const card = document.createElement('div');
        card.className = 'sub-card';
        card.innerHTML = `<div class="sub-card-header">${key}</div>`;

        const table = document.createElement('table');
        table.className = 'sub-table';
        
        let tbody = '';
        grouped[key].forEach(abs => {
            const groupObj = appData.groups.find(g => g.id === abs.group_id);
            const groupName = groupObj ? groupObj.name : `ID: ${abs.group_id}`;
            let lekcje = `${abs.from_lesson_id}-${abs.to_lesson_id}`;
            if (abs.from_lesson_id === 0 && abs.to_lesson_id === 10) lekcje = "Cały dzień";
            else if (abs.from_lesson_id === abs.to_lesson_id) lekcje = `${abs.from_lesson_id}`;
            const groupLink = `<a href="/timetable/group/${abs.group_id}" class="entity-link-substitution"">${groupName}</a>`

            tbody += `<tr><td>${groupLink}</td><td>${lekcje}</td><td>${abs.reason || ''}</td></tr>`;
        });
        
        table.innerHTML = `<thead><tr><th>Grupa</th><th>Lekcje</th><th>Powód</th></tr></thead><tbody>${tbody}</tbody>`;
        card.appendChild(table);
        DOM.groupAbsencesContainer.appendChild(card);
    }
}

export function renderRoomReservations() {
    if (!DOM.roomReservationsContainer || !DOM.roomReservationsSection) return;
    if (!currentState.roomReservationsData || currentState.roomReservationsData.length === 0) {
        if (DOM.roomReservationsSection) DOM.roomReservationsSection.style.display = 'none'; // Hide if no reservations
        return;
    }
    DOM.roomReservationsSection.style.display = 'block';
    DOM.roomReservationsContainer.innerHTML = '';

    const grouped = {}; // Group reservations by date
    currentState.roomReservationsData.forEach(res => {
        const d = new Date(res.date);
        const dayIndex = d.getDay() === 0 ? 6 : d.getDay() - 1;
        const dayName = DAY_NAMES[dayIndex] || "";
        const dateStr = `${d.getDate()} ${MONTH_NAMES[d.getMonth()]} (${dayName})`;
        if (!grouped[dateStr]) grouped[dateStr] = [];
        grouped[dateStr].push(res);
    });

    for (const key in grouped) { // Render each reservation card
        const card = document.createElement('div');
        card.className = 'sub-card';
        card.innerHTML = `<div class="sub-card-header">${key}</div>`;

        const table = document.createElement('table');
        table.className = 'sub-table';

        let tbody = '';
        grouped[key].sort((a, b) => a.lesson_number - b.lesson_number).forEach(res => {
            const teacherLink = `<a href="/timetable/teacher/${res.teacher_id}" class="entity-link-substitution">${res.teacher_full_name || res.teacher_initials}</a>`;
            const roomLink = `<a href="/timetable/room/${res.room_id}" class="entity-link-substitution">${res.room_short}</a>`;
            tbody += `<tr><td style="font-weight:500;">${res.lesson_number}</td><td>${BELLS[res.lesson_number] ? BELLS[res.lesson_number].start + '–' + BELLS[res.lesson_number].end : ''}</td><td>${teacherLink}</td><td>${roomLink}</td></tr>`;
        });

        table.innerHTML = `<thead><tr><th>Nr</th><th>Godz.</th><th>Nauczyciel</th><th>Sala</th></tr></thead><tbody>${tbody}</tbody>`;
        card.appendChild(table);
        DOM.roomReservationsContainer.appendChild(card);
    }
}