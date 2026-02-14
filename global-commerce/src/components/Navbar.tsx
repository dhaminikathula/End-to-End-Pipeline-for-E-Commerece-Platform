'use client';

import Link from 'next/link';
import { useLanguage } from '@/context/LanguageContext';
import { LANGUAGES } from '@/lib/data';
import styles from './Navbar.module.css';

export default function Navbar() {
    const { language, setLanguage, t } = useLanguage();

    return (
        <nav className={`${styles.navbar} glass`}>
            <div className="container">
                <div className={styles.navContainer}>
                    <Link href="/" className={styles.logo}>
                        Global<span className={styles.accent}>Bazaar</span>
                    </Link>

                    <div className={styles.searchBar}>
                        <input
                            type="text"
                            placeholder={t('searchPlaceholder')}
                            className={styles.input}
                        />
                        <button className={`${styles.searchButton} btn-primary`}>
                            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
                        </button>
                    </div>

                    <div className={styles.actions}>
                        <select
                            value={language}
                            onChange={(e) => setLanguage(e.target.value)}
                            className={styles.langSelect}
                        >
                            {LANGUAGES.map((lang) => (
                                <option key={lang.code} value={lang.code}>
                                    {lang.flag} {lang.name}
                                </option>
                            ))}
                        </select>

                        <button className={`${styles.iconBtn} btn-outline`}>
                            <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle></svg>
                        </button>
                        <button className={`${styles.iconBtn} btn-primary`}>
                            <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="9" cy="21" r="1"></circle><circle cx="20" cy="21" r="1"></circle><path d="M1 1h4l2.68 13.39a2 2 0 0 0 2 1.61h9.72a2 2 0 0 0 2-1.61L23 6H6"></path></svg>
                            <span className={styles.cartLabel}>{t('cart')}</span>
                        </button>
                    </div>
                </div>
            </div>
        </nav>
    );
}
