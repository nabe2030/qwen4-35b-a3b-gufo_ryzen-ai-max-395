import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np
from matplotlib.patches import Patch
plt.rcParams["font.family"]="DejaVu Sans"
plt.rcParams["axes.spines.top"]=False; plt.rcParams["axes.spines.right"]=False
C={"hip":"#1f62a8","vk":"#b54b00","gufo":"#6c3a96","vllm":"#1a7050","strata":"#7a7a7a"}
cs=[1,2,4,8,16,32]; xs=list(range(6))
hip=[42.48,64.90,88.01,100.62,118.77,122.29]; vk=[45.49,63.97,84.38,99.58,86.72,98.17]
gu=[80.18,80.55,80.66,80.83,80.13,80.42]; vl=[16.09,25.59,33.74,38.35,53.59,66.66]
O="figures/"
# 1
fig,ax=plt.subplots(figsize=(10,6),dpi=150)
ax.axvspan(-0.5,2.5,color="#eef3fa",zorder=0); ax.axvspan(2.5,5.5,color="#fbf1ea",zorder=0)
ax.text(1,131,"Personal use (concurrency 1-4)",ha="center",fontsize=11,color="#335")
ax.text(4,131,"Team / shared use (concurrency 8+)",ha="center",fontsize=11,color="#633")
ax.plot(xs,hip,"-o",color=C["hip"],lw=2.2,ms=7,label="llama.cpp HIP")
ax.plot(xs,vk,"-s",color=C["vk"],lw=2.2,ms=7,label="llama.cpp Vulkan")
ax.plot(xs,gu,"-D",color=C["gufo"],lw=2.2,ms=7,label="Gufo (1 GPU session)")
ax.plot(xs,vl,"-^",color=C["vllm"],lw=2.2,ms=8,label="vLLM ROCm (official FP8)")
ax.set_xticks(xs); ax.set_xticklabels([str(c) for c in cs]); ax.set_xlim(-0.5,5.5); ax.set_ylim(0,140)
ax.set_xlabel("Client concurrency (requests in flight)",fontsize=12); ax.set_ylabel("Aggregate output (tok/s)",fontsize=12)
ax.set_title("Qwen4-35B-A3B on Ryzen AI Max+ 395: concurrency vs. throughput",fontsize=14,loc="left")
ax.grid(axis="y",color="#ddd",lw=0.8); ax.legend(loc="lower right",fontsize=10,framealpha=0.95)
fig.text(0.99,0.01,"ShareGPT 200 prompts, thinking off, prompt cache disabled, one run per point.",ha="right",fontsize=9,color="#555")
fig.tight_layout(rect=(0,0.03,1,1)); fig.savefig(O+"fig1_throughput.png"); plt.close(fig)
# 2
th=[0.26721,0.37633,0.50731,0.67276,0.79791,1.17601]; tv=[0.32659,0.47381,0.55624,0.72222,1.01120,1.43619]
tg=[0.16512,2.04899,7.77790,19.35184,40.58780,82.07376]
fig,ax=plt.subplots(figsize=(10,6),dpi=150)
ax.axvspan(-0.5,2.5,color="#eef3fa",zorder=0); ax.axvspan(2.5,5.5,color="#fbf1ea",zorder=0)
ax.plot(xs,th,"-o",color=C["hip"],lw=2.2,ms=7,label="llama.cpp HIP")
ax.plot(xs,tv,"-s",color=C["vk"],lw=2.2,ms=7,label="llama.cpp Vulkan")
ax.plot(xs,tg,"-D",color=C["gufo"],lw=2.2,ms=7,label="Gufo (1 GPU session)")
ax.set_yscale("log"); ax.set_ylim(0.1,300); ax.set_yticks([0.1,1,10,100]); ax.set_yticklabels(["0.1 s","1 s","10 s","100 s"])
ax.set_xticks(xs); ax.set_xticklabels([str(c) for c in cs]); ax.set_xlim(-0.5,5.5)
ax.set_xlabel("Client concurrency",fontsize=12); ax.set_ylabel("Time to first content token (median, log)",fontsize=12)
ax.set_title("Concurrency vs. wait for the first content token",fontsize=14,loc="left")
ax.grid(axis="y",color="#ddd",lw=0.8); ax.legend(loc="upper left",fontsize=10,framealpha=0.95)
ax.annotate("0.17 s",(0,tg[0]),textcoords="offset points",xytext=(0,-18),ha="center",fontsize=10,color=C["gufo"])
ax.annotate("82 s",(5,tg[5]),textcoords="offset points",xytext=(0,10),ha="center",fontsize=10,color=C["gufo"])
fig.text(0.99,0.01,"Gufo values exclude its role-only start event and count to the first content token.",ha="right",fontsize=9,color="#555")
fig.tight_layout(rect=(0,0.03,1,1)); fig.savefig(O+"fig2_ttft.png"); plt.close(fig)
# 3
labels=["Gufo","Strata (tuned)","llama.cpp Vulkan","llama.cpp HIP"]
m512=[4+9/60,12+32/60,23+37/60,36+53/60]; m1m=[10+47/60,None,66+41/60,134+43/60]
fig,ax=plt.subplots(figsize=(10,5.6),dpi=150); ax.set_axisbelow(True)
y=np.arange(4); h=0.36; cols=[C["gufo"],C["strata"],C["vk"],C["hip"]]
ax.barh(y-h/2,m512,h,color=cols,alpha=0.5)
for i,v in enumerate(m1m):
    if v: ax.barh(y[i]+h/2,v,h,color=cols[i])
def fmt(m):
    mm=int(m); ss=round((m-mm)*60)
    return f"{mm//60}h {mm%60:02d}m {ss:02d}s" if mm>=60 else f"{mm}m {ss:02d}s"
for i,v in enumerate(m512): ax.text(v+1,y[i]-h/2,fmt(v),va="center",fontsize=10)
for i,v in enumerate(m1m):
    if v: ax.text(v+1,y[i]+h/2,fmt(v),va="center",fontsize=10)
ax.text(1,y[1]+h/2,"not measured",va="center",fontsize=10,color="#666")
ax.set_yticks(y); ax.set_yticklabels(labels,fontsize=11); ax.set_ylim(3.6,-0.6)
ax.set_xlim(0,165); ax.set_xlabel("Time to answer (minutes)",fontsize=12)
ax.set_title("Finding 3 records in a ledger (all runs 3/3 correct)",fontsize=14,loc="left")
ax.grid(axis="x",color="#ddd",lw=0.8)
ax.legend(handles=[Patch(color="#bbbbbb",label="~515K tokens (512K setting)"),Patch(color="#555555",label="~1.035M tokens (1M setting)")],loc="upper right",fontsize=10)
fig.text(0.99,0.01,"thinking high, prompt cache 0, one run each.",ha="right",fontsize=9,color="#555")
fig.tight_layout(rect=(0,0.03,1,1)); fig.savefig(O+"fig3_ledger.png"); plt.close(fig)
# 4
fig,ax=plt.subplots(figsize=(9,4.6),dpi=150); ax.set_axisbelow(True)
vals=[124.418,1.228]
ax.barh([0,1],vals,0.5,color=["#b9a3cf",C["gufo"]])
ax.set_xscale("log"); ax.set_xlim(0.5,600); ax.set_xticks([1,10,100]); ax.set_xticklabels(["1 s","10 s","100 s"])
ax.set_yticks([0,1]); ax.set_yticklabels(["1 GPU session","2 GPU sessions"],fontsize=12); ax.invert_yaxis()
for i,v in enumerate(vals): ax.text(v*1.15,i,f"{v:.1f} s",va="center",fontsize=12)
ax.set_xlabel("Short query: time to first content token (median, log)",fontsize=11)
ax.set_title("Short queries while Gufo reads a 515K-token ledger",fontsize=14,loc="left")
ax.grid(axis="x",color="#ddd",lw=0.8)
fig.text(0.99,0.01,"Median of 9 short queries sent during the long request's prefill.",ha="right",fontsize=9,color="#555")
fig.tight_layout(rect=(0,0.04,1,1)); fig.savefig(O+"fig4_sessions.png"); plt.close(fig)
# 5
fig,ax=plt.subplots(figsize=(9,5),dpi=150); ax.set_axisbelow(True)
lab=["Ryzen AI Max+ 395\nQwen4-35B-A3B + Gufo","DGX Spark\nQwen4-35B-A3B","DGX Spark\nQwen3.8-Flash-Next"]
first=[50,45,73]; cum=[135,139,128]; x=np.arange(3); w=0.36
ax.bar(x-w/2,first,w,color="#9db7d6",label="Pass on first attempt")
ax.bar(x+w/2,cum,w,color=C["hip"],label="Pass within 2 attempts")
for i in range(3):
    ax.text(x[i]-w/2,first[i]+3,str(first[i]),ha="center",fontsize=11); ax.text(x[i]+w/2,cum[i]+3,str(cum[i]),ha="center",fontsize=11)
ax.set_xticks(x); ax.set_xticklabels(lab,fontsize=10); ax.set_ylim(0,170)
ax.set_ylabel("Exercises passed (of 225)",fontsize=12); ax.set_title("Aider Polyglot (225 exercises)",fontsize=14,loc="left")
ax.grid(axis="y",color="#ddd",lw=0.8); ax.legend(loc="upper left",fontsize=10)
fig.tight_layout(); fig.savefig(O+"fig5_aider.png"); plt.close(fig)
