// ========================================================
// SHA-256 Hash Function (Works Locally - Includes Fallback)
// ========================================================
async function sha256(text) {
    if (window.crypto && window.crypto.subtle) {
        try {
            const encoder = new TextEncoder();
            const data = encoder.encode(text);
            const hash = await crypto.subtle.digest('SHA-256', data);
            return Array.from(new Uint8Array(hash))
                .map(b => b.toString(16).padStart(2, '0'))
                .join('');
        } catch (err) {
            console.warn('WebCrypto failed, using fallback hash.', err);
            return sha256Fallback(text);
        }
    } else {
        console.warn('crypto.subtle not available, using fallback hash.');
        return sha256Fallback(text);
    }
}

// ========================================================
// JavaScript SHA-256 fallback (pure JS, works offline)
// ========================================================
function sha256Fallback(ascii) {
    function rightRotate(value, amount) {
        return (value >>> amount) | (value << (32 - amount));
    }

    const mathPow = Math.pow;
    const maxWord = mathPow(2, 32);
    let result = '';

    const words = [];
    const asciiBitLength = ascii.length * 8;

    // changed this line ↓↓↓ from const → let
    let hash = [];
    const k = [];
    let primeCounter = 0;

    const isPrime = n => {
        for (let i = 2, sqrt = Math.sqrt(n); i <= sqrt; i++) {
            if (n % i === 0) return false;
        }
        return true;
    };

    for (let candidate = 2; primeCounter < 64; candidate++) {
        if (isPrime(candidate)) {
            hash[primeCounter] = (mathPow(candidate, 0.5) * maxWord) | 0;
            k[primeCounter++] = (mathPow(candidate, 1 / 3) * maxWord) | 0;
        }
    }

    ascii += '\x80'; // Append the bit '1' to the message
    while ((ascii.length % 64) - 56) ascii += '\x00';

    for (let i = 0; i < ascii.length; i++) {
        const j = ascii.charCodeAt(i);
        words[i >> 2] |= j << (((3 - i) % 4) * 8);
    }

    words.push((asciiBitLength / maxWord) | 0);
    words.push(asciiBitLength);

    for (let j = 0; j < words.length;) {
        const w = words.slice(j, (j += 16));
        const oldHash = hash.slice(0);

        for (let i = 0; i < 64; i++) {
            const w15 = w[i - 15], w2 = w[i - 2];

            const a = hash[0];
            const e = hash[4];

            const temp1 = hash[7] +
                (rightRotate(e, 6) ^ rightRotate(e, 11) ^ rightRotate(e, 25)) +
                ((e & hash[5]) ^ (~e & hash[6])) +
                k[i] +
                (w[i] = i < 16 ? w[i] : (
                    w[i - 16] +
                    (rightRotate(w15, 7) ^ rightRotate(w15, 18) ^ (w15 >>> 3)) +
                    w[i - 7] +
                    (rightRotate(w2, 17) ^ rightRotate(w2, 19) ^ (w2 >>> 10))
                ) | 0);

            const temp2 = (rightRotate(a, 2) ^ rightRotate(a, 13) ^ rightRotate(a, 22)) +
                ((a & hash[1]) ^ (a & hash[2]) ^ (hash[1] & hash[2]));

            hash = [(temp1 + temp2) | 0].concat(hash);
            hash[4] = (hash[4] + temp1) | 0;
            hash.pop();
        }

        for (let i = 0; i < 8; i++) {
            hash[i] = (hash[i] + oldHash[i]) | 0;
        }
    }

    for (let i = 0; i < 8; i++) {
        for (let j = 3; j + 1; j--) {
            const b = (hash[i] >> (j * 8)) & 255;
            result += ((b < 16 ? '0' : '') + b.toString(16));
        }
    }

    return result;
}

// ========================================================
// UI + Form Handling
// ========================================================

const container = document.querySelector('.container');
const signUpLink = document.querySelector('.SignUpLink');
const signInLink = document.querySelector('.SignInLink');
const loginForm = document.querySelector('.form-box.Login form');
const registerForm = document.querySelector('.form-box.Register form');

// Toggle between panels
signUpLink.addEventListener('click', (e) => {
    e.preventDefault();
    container.classList.add('active');
});

signInLink.addEventListener('click', (e) => {
    e.preventDefault();
    container.classList.remove('active');
});

// =====================
// LOGIN FORM SUBMIT (Updated for Flask JSON API)
// =====================
loginForm.addEventListener('submit', async (e) => {
    e.preventDefault();

    const username = e.target.querySelector('input[type="text"]').value.trim();
    const password = e.target.querySelector('input[type="password"]').value;

    if (!username || !password) {
        alert('Please enter username and password');
        return;
    }

    console.log('Attempting login...');

    const passwordHash = await sha256(password);
    const payload = {
        userName: username,
        passwordHash: passwordHash
    };

    try {
        const response = await fetch('/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        // Flask will now return JSON instead of redirect
        const result = await response.json();

        if (response.ok) {
            // alert('Login successful!');
            // redirect manually to /detect after success
            window.location.href = '/detect';
        } else {
            alert(result.error || 'Invalid credentials');
        }
    } catch (err) {
        console.error('Login error:', err);
        alert('Network error. Check console.');
    }
});


// =====================
// REGISTER FORM SUBMIT
// =====================
registerForm.addEventListener('submit', async (e) => {
    e.preventDefault();

    const username = e.target.querySelector('input[type="text"]').value.trim();
    const email = e.target.querySelector('input[type="email"]').value.trim();
    const password = e.target.querySelector('input[type="password"]').value;

    if (!username || !email || !password) {
        alert('Please fill all fields');
        return;
    }

    console.log('Attempting registration...');

    const passwordHash = await sha256(password);
    const payload = {
        userName: username,
        email: email,
        passwordHash: passwordHash
    };

    try {
        const response = await fetch('/api/registration', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        const result = await response.json();

        if (response.ok) {
            alert('Registration successful! Please login.');
            container.classList.remove('active');
            registerForm.reset();
        } else {
            alert(result.message || 'Registration failed');
        }
    } catch (err) {
        console.error('Registration error:', err);
        alert('Network error. Check console.');
    }
});
