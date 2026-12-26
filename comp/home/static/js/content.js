document.addEventListener('DOMContentLoaded', function() {
  var menuToggle = document.querySelector('.menu-toggle');
  var navLinks = document.querySelector('.nav-links');

  menuToggle.addEventListener('click', function() {
    navLinks.classList.toggle('show'); 
  });
});
  
function togglePrices(game) {
    game.classList.toggle('active');
}

function handleCurrencyChange(event) {
    const currency = event.target.value;
    document.cookie = `currency=${currency}; path=/; SameSite=Lax`;
    location.reload();
  }
  
document.addEventListener('DOMContentLoaded', function () {
  const dropdown = document.querySelector('.dropdown');
  const dropbtn = dropdown.querySelector('.dropbtn');
  const dropdownContent = dropdown.querySelector('.dropdown-content');

  dropbtn.addEventListener('click', function (event) {
    event.preventDefault();
    dropdownContent.classList.toggle('show');
    dropbtn.classList.toggle('active');
  });

  window.addEventListener('click', function (event) {
    if (!dropdown.contains(event.target)) {
      dropdownContent.classList.remove('show');
      dropbtn.classList.remove('active');
    }
  });
});