function copyID(event) {
    event.stopPropagation(); 
    const idText = document.getElementById('user-id-value').innerText;
    
    navigator.clipboard.writeText(idText).then(() => {
        const icon = document.querySelector('.id-copy i');
        const originalIcon = icon.innerText;
        
        icon.innerText = 'check'; 
        icon.style.color = '#28a745';
        
        setTimeout(() => {
            icon.innerText = originalIcon; 
            icon.style.color = '';
        }, 2000);
    }).catch(err => {
        console.error('Erro ao copiar: ', err);
    });
}

const dropdownBtn = document.getElementById('userDropdown');
const dropdownCard = document.getElementById('dropdownContent');

dropdownBtn.addEventListener('click', (e) => {
    const isVisible = dropdownCard.style.display === 'block';
    dropdownCard.style.display = isVisible ? 'none' : 'block';
    e.stopPropagation();
});

window.addEventListener('click', function(e){
    if(!dropdownBtn.contains(e.target)){
        dropdownCard.style.display = 'none';
    }
});

dropdownCard.addEventListener('click', (e) => {
    e.stopPropagation();
});

const sidebar = document.getElementById('sidebar');
sidebar.addEventListener('mouseenter', () => {
    sidebar.classList.add('expanded');
});
sidebar.addEventListener('mouseleave', () => {
    sidebar.classList.remove('expanded');
});