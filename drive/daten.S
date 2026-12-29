	.section .rodata.strecke,"",@
	.globl datei_strecke
	.p2align 4
datei_strecke:
	.incbin "run/n700s_route.bin"
	.globl datei_strecke_ende
datei_strecke_ende:
	.int8 0
	.size datei_strecke, .-datei_strecke
	.size datei_strecke_ende, 1
	.section .rodata.bahnhof,"",@
	.globl datei_bahnhof
datei_bahnhof:
	.incbin "run/n700s_bahnhof.txt"
	.globl datei_bahnhof_ende
datei_bahnhof_ende:
	.int8 0
	.size datei_bahnhof, .-datei_bahnhof
	.size datei_bahnhof_ende, 1
