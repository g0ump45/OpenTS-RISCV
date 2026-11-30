#include <lzo/lzo1x.h>
#include <miniaudio.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <assert.h>

int main(void)
{
    assert(sizeof(void*) == 8);
    assert(lzo_init() == LZO_E_OK);
    unsigned char source[8193], compressed[10000], restored[8193];
    for (unsigned i=0; i<sizeof(source); ++i) source[i]=(unsigned char)(i*17u+(i>>6));
    void *work=malloc(LZO1X_1_MEM_COMPRESS);
    assert(work);
    for (unsigned offset=0; offset<2; ++offset) {
        lzo_uint packed=sizeof(compressed)-offset, unpacked=sizeof(restored)-offset;
        assert(lzo1x_1_compress(source+offset,sizeof(source)-offset,compressed+offset,&packed,work)==LZO_E_OK);
        assert(lzo1x_decompress_safe(compressed+offset,packed,restored+offset,&unpacked,NULL)==LZO_E_OK);
        assert(unpacked==sizeof(source)-offset);
        assert(memcmp(source+offset,restored+offset,unpacked)==0);
    }
    free(work);
    /* Synthetic mono PCM16 WAV, two samples: no proprietary data. */
    const unsigned char wav[]={
        'R','I','F','F',40,0,0,0,'W','A','V','E',
        'f','m','t',' ',16,0,0,0,1,0,1,0,0x80,0xbb,0,0,
        0,0x77,1,0,2,0,16,0,'d','a','t','a',4,0,0,0,0,0,0xff,0x7f};
    ma_decoder decoder;
    ma_decoder_config config=ma_decoder_config_init(ma_format_s16,1,48000);
    assert(ma_decoder_init_memory(wav,sizeof(wav),&config,&decoder)==MA_SUCCESS);
    int16_t output[2]={-1,-1};
    ma_uint64 frames=0;
    assert(ma_decoder_read_pcm_frames(&decoder,output,2,&frames)==MA_SUCCESS);
    assert(frames==2 && output[0]==0 && output[1]==32767);
    ma_decoder_uninit(&decoder);
    puts("PASS riscv64: 64-bit pointers, aligned/unaligned LZO save-block roundtrip and miniaudio PCM WAV decode");
    return 0;
}
