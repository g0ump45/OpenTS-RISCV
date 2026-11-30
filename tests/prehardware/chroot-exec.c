#include <stdio.h>
#include <unistd.h>
int main(int argc, char **argv)
{
    if(argc<3 || chdir(argv[1])!=0) { perror("lab chdir"); return 125; }
    execv(argv[2],argv+2);
    perror("lab exec");
    return 125;
}
