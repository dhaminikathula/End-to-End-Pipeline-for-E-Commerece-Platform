'use client';

import React from 'react';
import Image from 'next/image';
import { useLanguage } from '@/context/LanguageContext';
import styles from './ProductCard.module.css';

interface ProductProps {
    id: string;
    name: string;
    price: number;
    currency: string;
    image: string;
    category: string;
}

export default function ProductCard({ product }: { product: ProductProps }) {
    const { t } = useLanguage();

    return (
        <div className={`${styles.card} glass-panel`}>
            <div className={styles.imageWrapper}>
                <Image
                    src={product.image}
                    alt={product.name}
                    fill
                    className={styles.image}
                />
                <div className={styles.categoryBadge}>{product.category}</div>
            </div>
            <div className={styles.content}>
                <h3 className={styles.productName}>{product.name}</h3>
                <p className={styles.productPrice}>{product.currency} {product.price.toFixed(2)}</p>
                <button className={`${styles.addToCartBtn} btn-primary`}>
                    {t('addToCart')}
                </button>
                <button className={`${styles.buyNowBtn} btn-outline`}>
                    {t('buyNow')}
                </button>
            </div>
        </div>
    );
}
