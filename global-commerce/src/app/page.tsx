'use client';

import React from 'react';
import { useLanguage } from '@/context/LanguageContext';
import { COUNTRIES, PRODUCTS } from '@/lib/data';
import CountryCard from '@/components/CountryCard';
import ProductCard from '@/components/ProductCard';
import styles from './page.module.css';

export default function Home() {
  const { t } = useLanguage();

  return (
    <div className={styles.container}>
      {/* Hero Section */}
      <section className={styles.heroSection}>
        <div className={styles.heroContent}>
          <h1 className="animate-fade-in text-5xl font-extrabold mb-4 bg-clip-text text-transparent bg-gradient-to-r from-blue-400 to-purple-600">
            {t('heroTitle')}
          </h1>
          <p className="animate-fade-in text-xl text-gray-300 mb-8 max-w-2xl mx-auto delay-100">
            {t('heroSubtitle')}
          </p>
          <div className="flex gap-4 justify-center animate-fade-in delay-200">
            <button className={`${styles.primaryBtn}`}>{t('exploreBtn')}</button>
            <button className={`${styles.secondaryBtn}`}>{t('allCountries')}</button>
          </div>
        </div>
        <div className={styles.heroBackground}></div>
      </section>

      {/* Featured Countries */}
      <section className="container mx-auto py-16 px-4">
        <h2 className="text-3xl font-bold mb-8 flex items-center gap-2">
          <span className="text-accent">🌍</span> {t('selectCountry')}
        </h2>
        <div className={styles.countryGrid}>
          {COUNTRIES.map((country) => (
            <CountryCard key={country.id} country={country} />
          ))}
        </div>
      </section>

      {/* Featured Products */}
      <section className="container mx-auto py-16 px-4 bg-white/5 rounded-3xl my-8">
        <h2 className="text-3xl font-bold mb-8 flex items-center gap-2">
          <span className="text-accent">🔥</span> {t('featuredProducts')}
        </h2>
        <div className={styles.productGrid}>
          {PRODUCTS.slice(0, 4).map((product) => (
            <ProductCard key={product.id} product={product} />
          ))}
        </div>
      </section>
    </div>
  );
}
