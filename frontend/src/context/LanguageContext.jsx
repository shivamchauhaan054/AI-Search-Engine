import React, { createContext, useContext, useState } from 'react';

const LanguageContext = createContext();

export const useLanguage = () => useContext(LanguageContext);

export const LanguageProvider = ({ children }) => {
    const [language, setLanguage] = useState('en'); // 'en' or 'jp'

    const toggleLanguage = () => {
        setLanguage((prev) => (prev === 'en' ? 'jp' : 'en'));
    };

    const translations = {
        en: {
            dashboard: "Dashboard",
            dataSources: "Data Sources",
            searchConfig: "Search Configuration",
            widgetCustomization: "Widget Customization",
            analytics: "Analytics",
            settings: "Settings",
            aiSearchEngine: "AI Search Engine",
            searchPlaceholder: "Search settings, analytics...",
            customizeWidget: "Customize the appearance and content of your chat widget.",
            applyChanges: "Apply Changes",
            newPage: "New Page",
            livePreview: "Live Preview",
            desktop: "Desktop",
            tablet: "Tablet",
            mobile: "Mobile",
            primaryColor: "Primary Color",
            fontFamily: "Font Family",
            textAndContent: "Text & Content",
            widgetTitle: "Widget Title",
            subtitle: "Subtitle",
            searchPlaceholderLabel: "Search Placeholder",
            welcomeMessage: "Welcome Message",
            brandIdentity: "Brand Identity",
            companyLogoUrl: "Company Logo URL",
            appearance: "Appearance"
        },
        jp: {
            dashboard: "ダッシュボード",
            dataSources: "データソース",
            searchConfig: "検索設定",
            widgetCustomization: "ウィジェットカスタマイズ",
            analytics: "アナリティクス",
            settings: "設定",
            aiSearchEngine: "AI検索エンジン",
            searchPlaceholder: "設定、アナリティクスを検索...",
            customizeWidget: "チャットウィジェットの外観とコンテンツをカスタマイズします。",
            applyChanges: "変更を適用",
            newPage: "新しいページ",
            livePreview: "ライブプレビュー",
            desktop: "デスクトップ",
            tablet: "タブレット",
            mobile: "モバイル",
            primaryColor: "メインカラー",
            fontFamily: "フォントファミリー",
            textAndContent: "テキストとコンテンツ",
            widgetTitle: "ウィジェットタイトル",
            subtitle: "サブタイトル",
            searchPlaceholderLabel: "検索プレースホルダー",
            welcomeMessage: "ウェルカムメッセージ",
            brandIdentity: "ブランドアイデンティティ",
            companyLogoUrl: "会社ロゴURL",
            appearance: "外観"
        }
    };

    const t = (key) => {
        return translations[language][key] || key;
    };

    return (
        <LanguageContext.Provider value={{ language, toggleLanguage, t }}>
            {children}
        </LanguageContext.Provider>
    );
};
