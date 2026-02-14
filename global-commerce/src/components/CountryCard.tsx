'use client';

import React from 'react';
import Link from 'next/link';
import Image from 'next/image';
import { useLanguage } from '@/context/LanguageContext';
import styles from './CountryCard.module.css';

interface CountryProps {
    id: string;
    name: string;
    image: string;
    description: string;
    flag: string;
}

export default function CountryCard({ country }: { country: CountryProps }) {
    const { t } = useLanguage();
    return (
        <Link id={`country-card-${country.id}`} href={`/countries/${country.id}`} className={styles.cardLink}>
            <div className={`${styles.card} glass-panel`}>
                <div className={styles.imageWrapper}>
                    <Image
                        src={country.image}
                        alt={country.name}
                        fill
                        className={styles.image}
                    />
                    <div className={styles.flagBadge}>
                        <span className={styles.flag}>{country.flag}</span>
                    </div>
                </div>
                <div className={styles.content}>
                    <h3 className={styles.name}>{country.name}</h3>
                    <p className={styles.description}>{country.description}</p>
                    <button className={`${styles.button} btn-outline`}>
                        {t('exploreBtn')}
                    </button>
                </div>
            </div>
        </Link>
    );
}
