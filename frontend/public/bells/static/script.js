(function () {
    const { bells, today_type, is_weekend } = JSON.parse(
        document.getElementById('bells-data').textContent
    );

    if (is_weekend) return;

    function toMinutes(str) {
        const [h, m] = str.split(':').map(Number);
        return h * 60 + m;
    }

    const use_shorten = today_type === 'shorten';

    const schedule = bells
        .filter(b => use_shorten ? b.shorten_start : b.start)
        .map(b => ({
            number: b.number,
            start: toMinutes(use_shorten ? b.shorten_start : b.start),
            end:   toMinutes(use_shorten ? b.shorten_end   : b.end),
        }));

    function nowMinutes() {
        const d = new Date();
        return d.getHours() * 60 + d.getMinutes() * 1 + d.getSeconds() / 60;
    }

    function getActiveBell(now) {
        if (today_type === 'canceled') return null;
        for (const b of schedule) {
            if (now >= b.start && now <= b.end) return b.number;
        }
        return null;
    }

    function getStatus(now) {
        if (today_type === 'canceled') return 'Dzisiaj lekcje odwołane';

        for (const b of schedule) {
            if (now >= b.start && now <= b.end) return `Trwa lekcja ${b.number}`;
        }
        if (schedule.length === 0) return '';
        if (now < schedule[0].start) return 'Lekcje jeszcze się nie zaczęły';
        if (now > schedule[schedule.length - 1].end) return 'Lekcje się już skończyły';
        return 'Przerwa';
    }

    function update() {
        const now = nowMinutes();
        const active = getActiveBell(now);

        const statusEl = document.getElementById('status-text');
        if (statusEl) statusEl.textContent = getStatus(now);

        document.querySelectorAll('tr[data-bell]').forEach(row => {
            const num = parseInt(row.dataset.bell, 10);
            const on = num === active;

            row.classList.toggle('row-active', on);

            const numEl = row.querySelector('.lesson-num');
            if (numEl) numEl.classList.toggle('lesson-num-active', on);

            const timeNormal = row.querySelector('.time-normal');
            if (timeNormal) timeNormal.classList.toggle('time-active', on && !use_shorten);

            const timeShorten = row.querySelector('.time-shorten');
            if (timeShorten) timeShorten.classList.toggle('time-active', on && use_shorten);
        });
    }

    update();
    setInterval(update, 30_000);
})();