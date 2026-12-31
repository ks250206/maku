import { defineConfig } from 'astro/config'
import starlight from '@astrojs/starlight'
import shiki from './src/grammar.mjs'

export default defineConfig({
  site: 'https://ks250206.github.io',
  base: process.env.SHIKI_BASE || '/',
  trailingSlash: 'always',
  integrations: [
    starlight({
      title: 'Maku',
      description: '状態更新と差分描画を分け端末なしでテストできる Shiki 用ターミナル UI ライブラリ Maku（幕）の公式ガイド',
      locales: { root: { label: '日本語', lang: 'ja' } },
      favicon: '/mark.svg',
      logo: { src: './public/mark.svg', alt: '' },
      social: [{ icon: 'github', label: 'GitHub', href: 'https://github.com/ks250206/maku' }],
      customCss: ['./src/styles/theme.css'],
      expressiveCode: { shiki: { langs: [shiki] } },
      sidebar: [
        {
          label: 'ガイド',
          items: ['guide/start', 'guide/layout-and-widgets', 'guide/events-and-testing'],
        },
        {
          label: 'リファレンス',
          items: ['reference/api'],
        },
      ],
    }),
  ],
})
