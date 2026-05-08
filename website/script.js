document.addEventListener('DOMContentLoaded', () => {

    // ========================================
    // Navbar: Scroll effect
    // ========================================
    const navbar = document.getElementById('navbar');
    let lastScroll = 0;

    window.addEventListener('scroll', () => {
        const currentScroll = window.scrollY;
        if (currentScroll > 40) {
            navbar.classList.add('scrolled');
        } else {
            navbar.classList.remove('scrolled');
        }
        lastScroll = currentScroll;
    }, { passive: true });

    // ========================================
    // Mobile Hamburger Menu
    // ========================================
    const hamburger = document.getElementById('hamburger');
    const mobileMenu = document.getElementById('mobile-menu');

    if (hamburger && mobileMenu) {
        hamburger.addEventListener('click', () => {
            const isOpen = mobileMenu.classList.contains('pointer-events-auto');
            if (!isOpen) {
                mobileMenu.classList.remove('opacity-0', 'pointer-events-none');
                mobileMenu.classList.add('pointer-events-auto');
            } else {
                mobileMenu.classList.add('opacity-0', 'pointer-events-none');
                mobileMenu.classList.remove('pointer-events-auto');
            }
        });

        // Close menu on link click
        mobileMenu.querySelectorAll('a').forEach(link => {
            link.addEventListener('click', () => {
                mobileMenu.classList.add('opacity-0', 'pointer-events-none');
                mobileMenu.classList.remove('pointer-events-auto');
            });
        });
    }

    // ========================================
    // Scroll Reveal Animations
    // ========================================
    const animatedElements = document.querySelectorAll('[data-animate]');

    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                const delay = entry.target.dataset.delay || 0;
                setTimeout(() => {
                    entry.target.classList.add('visible');
                }, parseInt(delay));
                observer.unobserve(entry.target);
            }
        });
    }, {
        threshold: 0.1,
        rootMargin: '0px 0px -40px 0px'
    });

    animatedElements.forEach(el => observer.observe(el));

    // ========================================
    // Stat Counter Animation
    // ========================================
    const statNumbers = document.querySelectorAll('.stat-number[data-count]');

    const counterObserver = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                const target = parseInt(entry.target.dataset.count);
                animateCounter(entry.target, target);
                counterObserver.unobserve(entry.target);
            }
        });
    }, { threshold: 0.5 });

    statNumbers.forEach(el => counterObserver.observe(el));

    function animateCounter(el, target) {
        let current = 0;
        const step = Math.max(1, Math.floor(target / 30));
        const interval = setInterval(() => {
            current += step;
            if (current >= target) {
                current = target;
                clearInterval(interval);
            }
            el.textContent = current;
        }, 40);
    }

    // ========================================
    // Supabase & SaaS Logic
    // ========================================
    const SUPABASE_URL = "https://jxyyglkuccpeogqpbjvs.supabase.co";
    const SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Imp4eXlnbGt1Y2NwZW9ncXBianZzIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NzgxMTk2ODAsImV4cCI6MjA5MzY5NTY4MH0.UcpWOooXkb_2F9ROWkjGkQkMfw3ITR520zzo6RGAuOg";
    
    // Use a different name for the instance to avoid collision with the CDN global 'supabase'
    const _supabase = supabase.createClient(SUPABASE_URL, SUPABASE_KEY);

    const authNavBtn = document.getElementById('auth-nav-btn');
    const mobileAuthBtn = document.getElementById('mobile-auth-btn');

    // Update UI based on User
    async function updateAuthUI() {
        const { data: { user } } = await _supabase.auth.getUser();
        
        if (user) {
            if (authNavBtn) {
                authNavBtn.textContent = '退出登录';
                authNavBtn.href = '#';
                authNavBtn.onclick = async (e) => {
                    e.preventDefault();
                    await _supabase.auth.signOut();
                    location.reload();
                };
            }
            if (mobileAuthBtn) {
                mobileAuthBtn.textContent = '退出登录';
                mobileAuthBtn.href = '#';
                mobileAuthBtn.onclick = async (e) => {
                    e.preventDefault();
                    await _supabase.auth.signOut();
                    location.reload();
                };
            }
        }
    }
    updateAuthUI();

    // Lemon Squeezy Integration removed since the app is free and uses direct tip links now.

    // ========================================
    // Smooth scroll for anchor links
    // ========================================
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            const targetId = this.getAttribute('href');
            if (targetId === '#') return;

            const targetEl = document.querySelector(targetId);
            if (targetEl) {
                e.preventDefault();
                targetEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
        });
    });
});