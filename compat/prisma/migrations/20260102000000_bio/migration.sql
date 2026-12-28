-- AlterTable
ALTER TABLE "users" ADD COLUMN     "bio" TEXT;

-- CreateIndex
CREATE INDEX "users_name_idx" ON "users"("name");

