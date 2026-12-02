#include <cstdint>
#include <algorithm>
#include <cmath>

extern "C" {

// 1. Grayscale
void cpp_grayscale(const uint8_t* src, uint8_t* dst, int w, int h) {
    for (int i = 0; i < w * h; ++i) {
        int idx = i * 3;
        uint8_t gray = static_cast<uint8_t>(0.299 * src[idx] + 0.587 * src[idx + 1] + 0.114 * src[idx + 2]);
        dst[idx] = dst[idx + 1] = dst[idx + 2] = gray;
    }
}

// 2. Binary Threshold (Black & White)
void cpp_bw(const uint8_t* src, uint8_t* dst, int w, int h, int thresh) {
    for (int i = 0; i < w * h; ++i) {
        int idx = i * 3;
        double gray = 0.299 * src[idx] + 0.587 * src[idx + 1] + 0.114 * src[idx + 2];
        uint8_t val = (gray >= thresh) ? 255 : 0;
        dst[idx] = dst[idx + 1] = dst[idx + 2] = val;
    }
}

// 3. Brightness
void cpp_brightness(const uint8_t* src, uint8_t* dst, int w, int h, int beta) {
    for (int i = 0; i < w * h * 3; ++i) {
        int val = static_cast<int>(src[i]) + beta;
        dst[i] = static_cast<uint8_t>(std::max(0, std::min(255, val)));
    }
}

// 4. Horizontal Flip
void cpp_flip(const uint8_t* src, uint8_t* dst, int w, int h) {
    for (int y = 0; y < h; ++y) {
        for (int x = 0; x < w; ++x) {
            int s_idx = (y * w + x) * 3;
            int d_idx = (y * w + (w - 1 - x)) * 3;
            dst[d_idx]     = src[s_idx];
            dst[d_idx + 1] = src[s_idx + 1];
            dst[d_idx + 2] = src[s_idx + 2];
        }
    }
}

// 5. Rotate 90 CW
void cpp_rotate90(const uint8_t* src, uint8_t* dst, int w, int h) {
    int out_w = h;
    for (int y = 0; y < h; ++y) {
        for (int x = 0; x < w; ++x) {
            int s_idx = (y * w + x) * 3;
            int d_idx = (x * out_w + (h - 1 - y)) * 3;
            dst[d_idx]     = src[s_idx];
            dst[d_idx + 1] = src[s_idx + 1];
            dst[d_idx + 2] = src[s_idx + 2];
        }
    }
}

}
