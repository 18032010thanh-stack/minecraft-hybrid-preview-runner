from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import subprocess,io,json
root=Path('delivery'); p=next(root.glob('*.mp4'))
times=[.7,2.5,4.5,7.0,8.5,9.5,10.8,12.1,13.3,15.5,17.5,19,20.5,22,23.5,25.5,27.8,30.8,32.2,33.2]
board=Image.new('RGB',(5*224,4*426),(24,28,30)); draw=ImageDraw.Draw(board)
for i,t in enumerate(times):
 b=subprocess.check_output(['ffmpeg','-v','error','-ss',str(t),'-i',str(p),'-frames:v','1','-vf','scale=216:384','-f','image2pipe','-vcodec','png','-']);x=i%5*224+4;y=i//5*426+4;board.paste(Image.open(io.BytesIO(b)).convert('RGB'),(x,y));draw.text((x+4,y+389),f'{t:.1f} s',fill='white')
board.save(root/'TRAIL_GUIDE_CONTACT_SHEET.jpg',quality=95)
