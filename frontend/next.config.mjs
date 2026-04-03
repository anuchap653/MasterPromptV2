/** @type {import('next').NextConfig} */
const nextConfig = {
  async rewrites() {
    return [
      {
        source: '/api/:path*',
        destination: 'http://127.0.0.1:8000/:path*', // ใช้ IP ตรงเพื่อความชัวร์
      },
    ];
  },
};

export default nextConfig;
