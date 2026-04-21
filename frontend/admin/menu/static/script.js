const buttons = document.querySelectorAll('.menu-btn');

buttons.forEach(btn => {
    btn.addEventListener('click', function(e) {
        let rect = this.getBoundingClientRect();
        let x = e.clientX - rect.left;
        let y = e.clientY - rect.top;

        let ripples = document.createElement('span');
        ripples.style.left = x + 'px';
        ripples.style.top = y + 'px';
        ripples.classList.add('ripple');
        
        this.appendChild(ripples);

        setTimeout(() => {
            ripples.remove();
        }, 800);
    });
});