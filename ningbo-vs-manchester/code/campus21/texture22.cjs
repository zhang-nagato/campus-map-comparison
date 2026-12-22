const sharp=require("sharp");
(async()=>{for(let k of ['N','M','S','R','A']){
 let result=await sharp("v2work/"+k+".svg",{limitInputPixels:70000000}).png({palette:true,colours:228,dither:0,effort:6}).toFile("v2work/"+k+".png");
 console.log(k,result.size)
}})()
