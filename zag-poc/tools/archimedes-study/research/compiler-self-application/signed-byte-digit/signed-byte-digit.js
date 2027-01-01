
const MIN=-(1n<<63n),MAX=(1n<<63n)-1n,MASK=(1n<<64n)-1n;
let state=0x9e3779b97f4a7c15n;
function next(){state=(state*6364136223846793005n+1442695040888963407n)&MASK;return BigInt.asIntN(64,state);}
function digitOriginal(x){const b=x&255n;const n=x-b;if(n<MIN||n>MAX||n%256n!==0n)throw Error("bound");return [b,n/256n];}
function digitShift(x){return [x&255n,x>>8n];}
let xs=new Set([MIN,MIN+1n,MIN+255n,MIN+256n,MAX,MAX-1n,MAX-255n,-257n,-256n,-255n,-1n,0n,1n,255n,256n,257n]);
for(let k=0;k<63;k++){let q=1n<<BigInt(k);for(const d of [-2n,-1n,0n,1n,2n])for(const s of [-1n,1n]){let x=s*q+d;if(x>=MIN&&x<=MAX)xs.add(x);}}
for(let k=0;k<100000;k++)xs.add(next());
let ids=0,byteChecks=0,widths=0,reconstructChecks=0;
for(const x of xs){
 let [b,q]=digitOriginal(x),[b2,q2]=digitShift(x);
 if(b!==b2||q!==q2||q*256n+b!==x) throw Error("one-step mismatch");
 ids++;
 let a=x,s=x,encoded=0n;
 for(let width=1;width<=8;width++){
   const [ba,qa]=digitOriginal(a),[bs,qs]=digitShift(s);
   if(ba!==bs||qa!==qs)throw Error("emitter mismatch");
   encoded|=ba<<BigInt((width-1)*8);
   if(encoded!==BigInt.asUintN(width*8,x))throw Error("reconstruction mismatch");
   a=qa;s=qs;byteChecks++;widths++;reconstructChecks++;
 }
}
const wrongTrunc=(-1n)/256n!==(-1n>>8n);
const badMask=((257n-(257n&127n))/256n)!==(257n>>8n) || ((129n-(129n&127n))%256n!==0n);
const wrongRadix=((255n-(255n&255n))/255n)!==(255n>>8n) || ((256n-(256n&255n))/255n)!==(256n>>8n);
// Independent nonpower counterexample: substituting shift8 for exact /255 even after proper normalization.
const nonPower=(510n-(510n%255n))/255n!==(510n>>8n);
const result={uniqueSigned64Inputs:xs.size,oneStepIdentities:ids,byteExtractionChecks:byteChecks,widthPrefixChecks:widths,reconstructChecks,wrongTruncRefused:wrongTrunc,wrongMaskRefused:badMask,nonPowerRefused:nonPower};

console.log(result);
