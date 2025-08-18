#!/usr/bin/env python3
"""
简单的Web图片查看器 - 用于远程查看生成的可视化图片
"""

import http.server
import socketserver
import os
import json
from urllib.parse import urlparse, parse_qs

class ImageViewerHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/':
            self.send_gallery_page()
        elif self.path == '/api/images':
            self.send_image_list()
        else:
            super().do_GET()
    
    def send_gallery_page(self):
        html_content = """
<!DOCTYPE html>
<html>
<head>
    <title>DriveMind Visualization Gallery</title>
    <meta charset="utf-8">
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; background: #f0f0f0; }
        .header { text-align: center; margin-bottom: 30px; }
        .gallery { display: grid; grid-template-columns: repeat(auto-fit, minmax(400px, 1fr)); gap: 20px; }
        .image-card { background: white; padding: 15px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        .image-card img { width: 100%; height: auto; border-radius: 4px; }
        .image-title { margin-top: 10px; font-weight: bold; text-align: center; }
        .controls { text-align: center; margin: 20px 0; }
        .btn { padding: 8px 16px; margin: 0 5px; background: #007bff; color: white; border: none; border-radius: 4px; cursor: pointer; }
        .btn:hover { background: #0056b3; }
        .animation-section { margin-top: 40px; padding: 20px; background: white; border-radius: 8px; }
        #currentFrame { font-size: 18px; margin: 10px 0; }
        #frameSlider { width: 80%; }
    </style>
</head>
<body>
    <div class="header">
        <h1>🚗 DriveMind Visualization Gallery</h1>
        <p>Generated from HighD Dataset - Remote Visualization Results</p>
    </div>
    
    <div class="controls">
        <button class="btn" onclick="loadSamples()">Load Sample Frames</button>
        <button class="btn" onclick="loadAnimation()">Load Animation Frames</button>
        <button class="btn" onclick="downloadAll()">Download Instructions</button>
    </div>
    
    <div class="animation-section" id="animationSection" style="display:none;">
        <h3>Animation Viewer</h3>
        <div id="currentFrame">Frame: 0</div>
        <input type="range" id="frameSlider" min="0" max="24" value="0" oninput="showFrame(this.value)">
        <br><br>
        <img id="animationImage" src="" style="width: 100%; max-width: 800px; border: 1px solid #ddd;">
    </div>
    
    <div class="gallery" id="gallery"></div>
    
    <script>
        let animationFrames = [];
        
        async function loadImages() {
            try {
                const response = await fetch('/api/images');
                const images = await response.json();
                return images;
            } catch (error) {
                console.error('Error loading images:', error);
                return [];
            }
        }
        
        async function loadSamples() {
            const images = await loadImages();
            const sampleImages = images.filter(img => img.startsWith('frame_'));
            displayGallery(sampleImages, 'Sample Frames');
            document.getElementById('animationSection').style.display = 'none';
        }
        
        async function loadAnimation() {
            const images = await loadImages();
            animationFrames = images.filter(img => img.startsWith('anim_frame_')).sort();
            
            if (animationFrames.length > 0) {
                document.getElementById('animationSection').style.display = 'block';
                document.getElementById('frameSlider').max = animationFrames.length - 1;
                showFrame(0);
                document.getElementById('gallery').innerHTML = '';
            }
        }
        
        function showFrame(index) {
            if (animationFrames.length > 0) {
                const frameName = animationFrames[index];
                const frameNumber = parseInt(frameName.match(/anim_frame_(\\d+)/)[1]);
                document.getElementById('currentFrame').textContent = `Frame: ${frameNumber + 1}/${animationFrames.length}`;
                document.getElementById('animationImage').src = frameName;
            }
        }
        
        function displayGallery(images, title) {
            const gallery = document.getElementById('gallery');
            gallery.innerHTML = `<h2 style="grid-column: 1 / -1; text-align: center;">${title}</h2>`;
            
            images.forEach(imageName => {
                const card = document.createElement('div');
                card.className = 'image-card';
                card.innerHTML = `
                    <img src="${imageName}" alt="${imageName}" loading="lazy">
                    <div class="image-title">${imageName}</div>
                `;
                gallery.appendChild(card);
            });
        }
        
        function downloadAll() {
            alert(`To download all visualization images:
            
1. Use SCP command:
   scp -r user@server:/path/to/visualization_output ./local_folder

2. Or use VS Code remote extension:
   Right-click on visualization_output folder → Download

3. Or use rsync:
   rsync -avz user@server:/path/to/visualization_output ./

4. Create video from animation frames:
   ffmpeg -r 10 -i anim_frame_%04d.png -c:v libx264 -pix_fmt yuv420p animation.mp4`);
        }
        
        // Auto-load samples on page load
        window.onload = loadSamples;
    </script>
</body>
</html>
        """
        
        self.send_response(200)
        self.send_header('Content-type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(html_content.encode('utf-8'))
    
    def send_image_list(self):
        """发送图片文件列表"""
        try:
            files = [f for f in os.listdir('.') if f.endswith('.png')]
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(files).encode('utf-8'))
        except Exception as e:
            self.send_error(500, str(e))

def start_server(port=8081):
    """启动图片查看服务器"""
    os.chdir('/home/coder-gw/autodrive/DriveMind/local_demo/visualization_output')
    
    with socketserver.TCPServer(("", port), ImageViewerHandler) as httpd:
        print(f"🌐 图片查看服务器启动")
        print(f"   访问地址: http://localhost:{port}")
        print(f"   工作目录: {os.getcwd()}")
        print(f"   按 Ctrl+C 停止服务器")
        
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n👋 服务器已停止")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description='DriveMind图片查看服务器')
    parser.add_argument('--port', type=int, default=8081, help='服务器端口')
    args = parser.parse_args()
    
    start_server(args.port)
